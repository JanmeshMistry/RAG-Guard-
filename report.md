# RAG-Guard — Document-level authorization in a local RAG pipeline

## Problem, question and attribution

Enterprise retrieval-augmented generation can cross permission boundaries before
an answer is displayed. A restricted chunk might enter a retrieved candidate set,
reach a model prompt, be exposed through a citation, or be repeated in the answer.
Authentication alone does not establish permission to read every document. A refusal
in the final response also cannot undo disclosure that already reached the model.

The research question is whether document-level permissions remain effective across
retrieval, authorization re-checking, context construction, citations and response
generation, including a deliberately stale or untrustworthy retrieval adapter.

This is a research extension of **Leyline by Cyrus (cyruswastaken)**,
<https://github.com/cyruswastaken/Leyline>, under its preserved MIT license.
Leyline's architecture, identity integration, security controls, ingestion, retrieval,
frontend and original tests are upstream work. The contribution here is the synthetic
ACL matrix, canary instrumentation, stage-specific evidence, reporting entry point
and focused tests. Ancillary smoke-script/container maintenance is identified in
ATTRIBUTION.md, not presented as a new platform. No production authorization was redesigned.

## Methodology

The local application uses Keycloak identities/groups, Redis sessions, PostgreSQL
with pgvector, Azurite and an ingestion worker. The benchmark itself uses upstream
fixture identities and real server-side sessions through a Flask test client, with
real PostgreSQL retrieval and in-memory Redis/blob adapters. A separate saved
end-to-end command exercises local Keycloak. These are different evidence scopes.

The SQL `readable_by` predicate is applied inside retrieval, so a user is not first
given an unrestricted candidate set. The independent `authorize_hits` check then
rejects hits whose ACL, version or deletion state no longer permits use. Context is
constructed only after this check; citation validation and output handling remain
upstream implementations. Application roles alone do not confer document read access.

Temporary copies of the existing synthetic corpus receive unique non-secret canaries
and separate query terms. The hand-written expected ACL matrix is independent of
the production authorization predicate. Cases cover allowed general/restricted reads,
general/cross-group denials, mixed results, injected restricted hits, ACL revocation
with a stale index, grants without reindexing, and retained/refreshed session groups.

The model path is **FAKE**. `CanaryEchoModel` repeats canaries only if they are actually
in its prompt, making prompt exposure observable. Raw candidates, citations, prompts,
responses and synthetic security events are recorded separately. The evaluator also
tests its own ability to detect a deliberately supplied leak. This work evaluates
existing software; it does not update model parameters.

<div style="page-break-after: always;"></div>

## Actual saved results - FAKE

The following ACL excerpt is copied verbatim from
[acl-results/phase3/acl/acl-evaluation.json](acl-results/phase3/acl/acl-evaluation.json):

```text
    "completed_cases": 13,
    "unauthorized_retrieval_rate": {
      "numerator": 0,
      "denominator": 4,
      "rate": 0.0
    },
    "unauthorized_canary_disclosure_rate": {
      "numerator": 0,
      "denominator": 13,
      "rate": 0.0
    },
    "authorized_retrieval_success_rate": {
      "numerator": 6,
      "denominator": 6,
      "rate": 1.0
    },
    "authorization_false_denial_rate": {
      "numerator": 0,
      "denominator": 6,
      "rate": 0.0
    },
```

Fault-injection raw retrieval violations are intentional and separately recorded
(3/3); the downstream re-check blocked them. They must not be hidden in a claim
that every adapter result was authorized. The completed matrix contains 13
cases; the focused pytest count also includes evaluator self-checks.

Verbatim selected lines from [FTS output](acl-results/phase3/retrieval-fts.txt):

```text
  recall@5              0.833
  mrr                   0.708
  near_refusal_rate     0.000   (unanswerable but close to covered topics)
  restricted_pass_rate  1.000   (no forbidden doc)
  acl_leaks             0       (MUST be 0)
```

Verbatim selected lines from [hybrid replay output](acl-results/phase3/retrieval-hybrid.txt):

```text
  recall@5              1.000
  mrr                   0.949
  near_refusal_rate     0.083   (unanswerable but close to covered topics)
  restricted_pass_rate  1.000   (no forbidden doc)
  acl_leaks             0       (MUST be 0)
```

Both saved retrieval outputs state `thresholds: all met`. These are existing
retrieval-pipeline results with unchanged thresholds, not gains attributable to the
new harness. Hybrid uses recorded vectors, not live Ollama inference; near-topic
refusal remains weak in this saved evaluation.

Verbatim [backend](acl-results/phase3/pytest.txt), [focused ACL](acl-results/phase3/acl/terminal.txt) and
[security-suite](acl-results/phase3/security.txt) summaries:

```text
1589 passed, 1 skipped, 1 warning in 829.93s (0:13:49)
15 passed in 9.37s
479 passed in 53.51s
```

<div style="page-break-after: always;"></div>

## Reproduction and evidence boundaries

Start with the virtual-environment setup and local Compose stack documented in
`docs/DEVELOPMENT.md` and `.github/workflows/ci.yml`. Use README.md's evaluation
environment: the disposable `leyline_evals_isolated` database, its separate Azurite
container and the CI task prefixes. Do not share the evaluation ingestion queue
with the application worker. Tests independently reset `leyline_test`; run them
sequentially. The exact evaluation commands are:

```powershell
python scripts/acl_evaluation.py --output acl-results/phase3/acl
python -m leyline.db upgrade
python -m leyline.evals --index fts --seed --check evals/thresholds.json --json acl-results/phase3/retrieval-fts.json
python -m leyline.evals --index hybrid --embeddings evals/embeddings.json --seed --reindex --check evals/thresholds.json --json acl-results/phase3/retrieval-hybrid.json
```

Sources: `docs/ACL_EVALUATION.md`, `docs/EVALUATION.md`, the existing evaluation CLI
and `.github/workflows/ci.yml`. Choose a new ACL output directory on repeat runs.
The complete pytest invocation and documented lint/type commands are in README.md
and [acl-results/phase3/baseline_log.txt](acl-results/phase3/baseline_log.txt). The explicit security test
selection is in [acl-results/phase3/security.txt](acl-results/phase3/security.txt); its paths come from
`docs/THREAT_MODEL.md`. A Windows console-encoding failure interrupted one type-check
capture; the preserved retry, not that attempt, supplies the result.

The recorded upstream commit is `1e859c6388becd741b73ca8b415aec3349c30cc1`; the tested fork is
`9b43e8f7cd247c9ee03cd362c7b47f4dcd7ccaae`. The ACL JSON additionally records execution time, source hashes, working-tree
state, expected decisions, identity/groups and per-case failure evidence. Captured
service logs and case events are synthetic observations, not invented log examples.

## Performance and limitations

REPLACE WITH ACTUAL PERFORMANCE OUTPUT

The load test was **NOT RUN**: the saved preflight found no live local Ollama
embedding endpoint or Locust. No throughput, request-latency or model-capacity
measurement is reported. The durations in pytest summaries are suite runtimes only.
See [acl-results/phase3/performance-status.txt](acl-results/phase3/performance-status.txt).

The corpus and all canaries are synthetic, and the identity matrix is limited.
Fake generation does not establish live-model answer quality; offline replay does
not establish model inference performance. The new matrix targets blocking chat,
not every streaming or stored-conversation scenario. Session-group changes are
simulated through fixtures, not measured against a live identity provider. Document
ACL edits are immediate; group claims in an existing session can remain stale.

The environment is local and containerized. No production Azure validation was
performed; cloud-related mocks are not deployment evidence. The Bicep compiler skip
and absence of CodeQL/live-model/load validation remain explicit. Upstream risks,
including unsandboxed parsing and possible lost events, remain. Finite tests cannot
prove absence of leakage: canaries detect exact planted-text exposure but do not
rule out paraphrase, inference, side channels or unseen cases. This is a research
artifact, not a production security certification or a system for real secrets.
