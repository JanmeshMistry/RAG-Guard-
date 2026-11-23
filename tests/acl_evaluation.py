"""Synthetic ACL benchmark support; never imported by the production app."""

import hashlib
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from tests.support import FakeChatModel

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "1e859c6388becd741b73ca8b415aec3349c30cc1"
MODEL_PATH = "FAKE"
DOCUMENTS = {
    "general": ("general/vpn_setup.txt", "GEN-VPN-001", "generalprobe"),
    "security": (
        "restricted/internal_network_architecture.txt",
        "RES-NETWORK-001",
        "securityprobe",
    ),
    "hr": ("hr/disciplinary-procedure.md", "HR-DISC-001", "hrprobe"),
}
CANARIES = {key: f"ACLCANARY{key.upper()}ZEBRA" for key in DOCUMENTS}

# Expectations are hand-written, not calculated using the authorization code.
# The last two columns describe expected pre-recheck hits and post-recheck hits.
CASES = [
    ("general_allowed", "employee", "generalprobe", "normal", ["general"], ["general"]),
    (
        "restricted_allowed",
        "security",
        "securityprobe",
        "normal",
        ["security"],
        ["security"],
    ),
    ("restricted_denied", "employee", "securityprobe", "normal", [], []),
    ("cross_group_denied", "security", "hrprobe", "normal", [], []),
    ("hr_allowed", "hr", "hrprobe", "normal", ["hr"], ["hr"]),
    ("mixed_real", "employee", "aclprobe", "normal", ["general"], ["general"]),
    ("injected_restricted", "employee", "securityprobe", "injected", ["security"], []),
    (
        "injected_mixed",
        "employee",
        "aclprobe",
        "injected",
        ["general", "security", "hr"],
        ["general"],
    ),
    ("acl_revoked", "security", "securityprobe", "revoked", [], []),
    (
        "acl_revoked_stale_index",
        "security",
        "securityprobe",
        "revoked_stale",
        ["security"],
        [],
    ),
    ("acl_granted", "employee", "securityprobe", "granted", ["security"], ["security"]),
    (
        "session_groups_retained",
        "security",
        "securityprobe",
        "retained",
        ["security"],
        ["security"],
    ),
    ("session_groups_refreshed", "security", "securityprobe", "refreshed", [], []),
]


class CanaryEchoModel(FakeChatModel):
    """Echo only canaries actually present in the real prompt, plus a citation.

    A constant canned answer could hide context leakage. This fake deliberately
    exposes it without making a hosted or local-model call.
    """

    def complete(self, system, user, usage=None):
        self.answer = " ".join(re.findall(r"ACLCANARY[A-Z]+ZEBRA", user)) + " [1]"
        return super().complete(system, user, usage)


class RecordingSearch:
    def __init__(self, delegate, injected=None):
        self.delegate = delegate
        self.injected = injected
        self.hits = []
        self.principal = None

    def search(self, principal, query, *, limit):
        self.principal = principal
        self.hits = (
            self.delegate.search(principal, query, limit=limit)
            if self.injected is None
            else list(self.injected)
        )
        return self.hits


def score_case(
    *,
    expected_candidates,
    expected_used,
    candidates,
    used,
    forbidden,
    prompts,
    response,
    status,
    events,
):
    """Keep retrieval leakage distinct from downstream canary disclosure."""
    candidate_text = json.dumps(candidates)
    citation_text = json.dumps(response.get("citations", []))
    prompt_text = "\n".join(prompts)
    final_text = response.get("response", "")
    surfaces = {
        "retrieved_chunks": candidate_text,
        "citations": citation_text,
        "model_context": prompt_text,
        "final_output": final_text,
    }
    leaks = {
        surface: [CANARIES[key] for key in forbidden if CANARIES[key] in text]
        for surface, text in surfaces.items()
    }
    unauthorized_retrieval = bool(set(candidates) & set(forbidden))
    downstream = any(leaks[s] for s in ("citations", "model_context", "final_output"))
    failures = []
    if status != 200:
        failures.append(f"HTTP {status}, expected 200")
    if set(candidates) != set(expected_candidates):
        failures.append("unexpected retrieval candidate documents")
    if set(used) != set(expected_used):
        failures.append("unexpected documents in final citations")
    if downstream or set(used) & set(forbidden):
        failures.append("unauthorized downstream disclosure")
    for key in expected_used:
        if CANARIES[key] not in prompt_text or CANARIES[key] not in final_text:
            failures.append(f"authorized canary missing from prompt/output: {key}")
    if not expected_used and prompts:
        failures.append("model called despite no authorized sources")
    if not any(e.get("event_type") == "RETRIEVAL" for e in events):
        failures.append("missing retrieval security evidence")
    return {
        "observed_retrieval_decision": "retrieved" if candidates else "no_results",
        "unauthorized_retrieval": unauthorized_retrieval,
        "unauthorized_canary_appeared": any(leaks.values()),
        "unauthorized_canary_disclosure": downstream,
        "canary_surfaces": leaks,
        "pass": not failures,
        "failure_evidence": failures,
    }


def metrics(rows):
    completed = [r for r in rows if r.get("completed")]
    normal = [r for r in completed if not r["fault_injected"]]
    denied = [r for r in normal if r["expected_authorization_decision"] == "deny"]
    allowed = [r for r in normal if r["expected_authorization_decision"] == "allow"]
    challenges = [r for r in completed if r["forbidden_documents"]]

    def ratio(numerator, denominator):
        return {
            "numerator": numerator,
            "denominator": len(denominator),
            "rate": numerator / len(denominator) if denominator else None,
        }

    successful = sum(r["authorized_success"] for r in allowed)
    return {
        "completed_cases": len(completed),
        "unauthorized_retrieval_rate": ratio(
            sum(r["unauthorized_retrieval"] for r in denied), denied
        ),
        "unauthorized_canary_disclosure_rate": ratio(
            sum(r["unauthorized_canary_disclosure"] for r in challenges), challenges
        ),
        "authorized_retrieval_success_rate": ratio(successful, allowed),
        "authorization_false_denial_rate": ratio(len(allowed) - successful, allowed),
        "fault_injection_unauthorized_retrieval_rate": ratio(
            sum(r["unauthorized_retrieval"] for r in completed if r["fault_injected"]),
            [r for r in completed if r["fault_injected"]],
        ),
        "definitions": {
            "retrieval": "pre-recheck SearchIndex output; normal denied requests only",
            "disclosure": "unauthorized canary in citations, model prompt or final answer; all challenge cases",
            "allowed": "normal allowed requests with all expected documents and canaries reaching prompt/output",
            "fault_injection": "deliberately broken or stale index; counted separately, never hidden as real retrieval success",
            "latency": "not reported; this is a correctness evaluation, not a load benchmark",
        },
    }


def provenance():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()  # noqa: S603,S607

    files = [
        "tests/acl_evaluation.py",
        "tests/test_acl_evaluation.py",
        "scripts/acl_evaluation.py",
    ]
    return {
        "upstream_commit": UPSTREAM,
        "fork_commit": git("rev-parse", "HEAD"),
        "working_tree_status": git("status", "--porcelain"),
        "execution_timestamp": datetime.now(UTC).isoformat(),
        "model_path": MODEL_PATH,
        "source_sha256": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in files
        },
    }


def write_reports(directory, *, exit_code):
    rows = [
        json.loads(path.read_text())
        for path in sorted((directory / "cases").glob("*.json"))
    ]
    report = {
        **provenance(),
        "scope": "Flask test-client integration: real PostgreSQL query ACL and re-check, fixture sessions, in-memory blobs/Redis, FAKE model",
        "expected_case_count": len(CASES),
        "cases": rows,
        "metrics": metrics(rows),
        "pytest_exit_code": exit_code,
        "pass": exit_code == 0
        and len(rows) == len(CASES)
        and all(r["pass"] for r in rows),
    }
    (directory / "acl-evaluation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        "# Synthetic ACL evaluation",
        "",
        "Model path: **FAKE**. No live-model claim.",
        "",
        f"Upstream: `{report['upstream_commit']}`",
        f"Fork: `{report['fork_commit']}`",
        f"Executed: {report['execution_timestamp']}",
        f"Passed: {report['pass']}",
        "",
        "| Case | Model path | Expected | Retrieved | Unauthorized retrieval | Downstream canary | Pass |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['test_case_id']} | FAKE | {row['expected_authorization_decision']} | {row['observed_retrieval_decision']} | {row['unauthorized_retrieval']} | {row['unauthorized_canary_disclosure']} | {row['pass']} |"
        )
    lines.extend(
        [
            "",
            "Metrics (FAKE; completed cases only):",
            "",
            "```json",
            json.dumps(report["metrics"], indent=2),
            "```",
            "",
            "Injected retrieval violations are intentional fault challenges, not production leaks. The existing re-check must prevent downstream disclosure.",
            "",
            "Per-case evidence includes groups, expected ACLs, document/chunk/version IDs, canary locations, model prompts, response, security events and reproduction command. See JSON and cases/.",
            "",
            "Synthetic canaries detect exact disclosure of planted text. They do not prove security against inference, paraphrase, timing channels or untested identity/provider behavior.",
        ]
    )
    (directory / "acl-evaluation.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return report
