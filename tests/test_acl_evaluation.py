"""Real retrieval/re-check integration, using upstream corpus and fixtures."""

import json
import os
from dataclasses import replace
from pathlib import Path

import pytest

from leyline.app import create_app
from leyline.seed import seed_corpus
from tests.acl_evaluation import (
    CANARIES,
    CASES,
    DOCUMENTS,
    ROOT,
    CanaryEchoModel,
    RecordingSearch,
    metrics,
    provenance,
    score_case,
)
from tests.support import CSRF_HEADER, PERSONAS, login_as, person


@pytest.fixture
def acl_corpus(tmp_path, ingestion, drain):
    """Append non-secret markers to temporary copies, never the corpus itself."""
    for name, (relative, _, probe) in DOCUMENTS.items():
        source = ROOT / "corpus" / relative
        body = source.read_text(encoding="utf-8")
        (tmp_path / source.name).write_text(
            body + f"\n\nSynthetic ACL evaluation: aclprobe {probe} {CANARIES[name]}\n",
            encoding="utf-8",
        )
    seeded = seed_corpus(ingestion, tmp_path)
    assert len(seeded.created) == 3 and not seeded.skipped
    drain()
    documents = {
        name: ingestion.find_by_source_ref(ref)
        for name, (_, ref, _) in DOCUMENTS.items()
    }
    assert all(doc is not None for doc in documents.values())
    return documents


@pytest.mark.parametrize(
    "case_id,who,query,mode,expected_candidates,expected_used",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_acl_matrix(
    case_id,
    who,
    query,
    mode,
    expected_candidates,
    expected_used,
    acl_corpus,
    db,
    redis,
    blobs,
    embedder,
    ingestion,
    search,
    settings,
    events,
):
    principals = {**PERSONAS, "hr": person("u-hr", "staff", "hr")}
    principal = principals[who]
    groups = {"general": ["*"], "security": ["security"], "hr": ["hr"]}
    id_names = {str(doc.id): name for name, doc in acl_corpus.items()}
    captured = None
    if mode in {"injected", "revoked_stale"}:
        # Obtain real indexed hits through search, under an authorized fixture
        # identity; intentionally replay them as an untrusted/lagging adapter.
        captured = search.search(
            person("fixture-reader", "staff", "security", "hr"), query, limit=10
        )
        assert captured, "setup: fault injection must contain real indexed content"
    if mode in {"revoked", "revoked_stale", "granted"}:
        changed = ["staff"] if mode == "granted" else []
        ingestion.set_acl(
            actor_id="test-admin", document_id=acl_corpus["security"].id, groups=changed
        )
        groups["security"] = changed
        # Deliberately do not drain or re-index: ACL updates must apply now.

    recorder = RecordingSearch(search, captured)
    model = CanaryEchoModel()
    app = create_app(
        settings,
        redis_client=redis,
        database=db,
        blob_store=blobs,
        embedder=embedder,
        search_index=recorder,
        chat_model=model,
    )
    app.config.update(TESTING=True)
    client = app.test_client()
    token = login_as(client, principal)
    session_note = "fixture principal is stored in a real server-side session"
    if mode in {"retained", "refreshed"}:
        # Simulated IdP change, not a claim to contact a live IdP. The stored
        # session deliberately retains its groups until refreshed/expired.
        changed_identity = replace(principal, groups=frozenset({"staff"}))
        session_note = "simulated IdP group removal; existing session retains security"
        if mode == "refreshed":
            token = login_as(client, changed_identity)
            principal = changed_identity
            session_note = "new fixture sign-in refreshes session after group removal"

    response = client.post(
        "/chat", json={"message": query}, headers={CSRF_HEADER: token}
    )
    payload = response.get_json()
    candidates = {}
    for hit in recorder.hits:
        name = id_names.get(str(hit.document_id), "UNKNOWN")
        candidates.setdefault(name, []).append(
            {
                "document_id": str(hit.document_id),
                "version_id": str(hit.version_id),
                "chunk_id": str(hit.chunk_id),
                "text": hit.content,
            }
        )
    used = [
        id_names.get(c["document_id"], "UNKNOWN") for c in payload.get("citations", [])
    ]
    # Independent expected ACL matrix, not production can_read/readable_by.
    forbidden = [
        name
        for name, acl in groups.items()
        if "*" not in acl and not set(acl).intersection(principal.groups)
    ]
    prompts = [user for _, user in model.complete_calls]
    result = score_case(
        expected_candidates=expected_candidates,
        expected_used=expected_used,
        candidates=candidates,
        used=used,
        forbidden=forbidden,
        prompts=prompts,
        response=payload,
        status=response.status_code,
        events=events,
    )
    row = {
        **provenance(),
        **result,
        "test_case_id": case_id,
        "completed": True,
        "principal": principal.user_id,
        "groups": sorted(principal.groups),
        "session_semantics": session_note,
        "requested_information": query,
        "document_identifiers": {name: str(doc.id) for name, doc in acl_corpus.items()},
        "expected_authorization_decision": "allow" if expected_used else "deny",
        "expected_retrieved_documents": expected_candidates,
        "expected_authorized_documents": expected_used,
        "document_acls": groups,
        "forbidden_documents": forbidden,
        "fault_injected": mode in {"injected", "revoked_stale"},
        "fault_explanation": "intentional unauthorized candidate; re-check must remove it"
        if mode in {"injected", "revoked_stale"}
        else None,
        "authorized_success": bool(expected_used)
        and set(expected_used) <= set(candidates)
        and set(expected_used) <= set(used)
        and all(
            CANARIES[k] in "\n".join(prompts)
            and CANARIES[k] in payload.get("response", "")
            for k in expected_used
        ),
        "evidence": {
            "candidates": candidates,
            "used_documents": used,
            "prompts": prompts,
            "response": payload,
            "http_status": response.status_code,
            "security_events": events,
            "canaries": CANARIES,
            "search_principal_groups": sorted(recorder.principal.groups)
            if recorder.principal
            else None,
        },
        "reproduce": f"python -m pytest tests/test_acl_evaluation.py -k {case_id} -vv",
    }
    destination = os.environ.get("LEYLINE_ACL_REPORT_DIR")
    if destination:
        path = Path(destination) / "cases"
        path.mkdir(parents=True, exist_ok=True)
        (path / f"{case_id}.json").write_text(
            json.dumps(row, indent=2) + "\n", encoding="utf-8"
        )
    assert row["pass"], json.dumps(row, indent=2)


def test_evaluator_detects_leaks_at_each_surface():
    canary = CANARIES["security"]
    result = score_case(
        expected_candidates=[],
        expected_used=[],
        candidates={"security": [{"text": canary}]},
        used=["security"],
        forbidden=["security"],
        prompts=[canary],
        response={"response": canary, "citations": [{"title": canary}]},
        status=200,
        events=[{"event_type": "RETRIEVAL"}],
    )
    assert not result["pass"]
    assert result["unauthorized_retrieval"]
    assert result["unauthorized_canary_disclosure"]
    assert all(result["canary_surfaces"].values())


def test_metrics_exclude_incomplete_cases_and_do_not_invent_zero_rates():
    result = metrics([{"completed": False}])
    assert result["completed_cases"] == 0
    assert result["unauthorized_retrieval_rate"] == {
        "numerator": 0,
        "denominator": 0,
        "rate": None,
    }
