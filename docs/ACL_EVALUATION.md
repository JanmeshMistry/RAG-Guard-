# Synthetic document ACL evaluation

This fork's contribution is an automated authorization matrix, non-secret
canaries, stage-specific measurements and reproducible JSON/Markdown reports.
The platform and its security controls remain upstream work by Cyrus
(`cyruswastaken`): https://github.com/cyruswastaken/Leyline. See ATTRIBUTION.md.

## Run locally

Use Python 3.11+ in a virtual environment with `requirements-dev.txt` and the
editable package installed as described in DEVELOPMENT.md. Start PostgreSQL
with `docker compose up -d postgres`. No hosted model, API key, GPU or cloud
account is needed. The standard test fixtures create and reset `leyline_test`;
never point `TEST_DATABASE_URL` at a database containing valuable data. Do not
run another backend test process against the same test database concurrently.

Focused gate:

```bash
python -m pytest tests/test_acl_evaluation.py -vv
```

Generate reports and run that same focused gate:

```bash
python scripts/acl_evaluation.py --output acl-results/run-01
```

The output directory must be new or empty. The command exits nonzero on any
test failure, missing database, incomplete matrix or disclosure failure. It
writes `acl-evaluation.json`, `acl-evaluation.md`, per-case JSON, `pytest.xml`
and `terminal.txt`. Each case has its exact reproduction command; source hashes,
Git commit and dirty status distinguish committed code from pending changes.
Reports contain only fixture identities and synthetic text, never real secrets.

Complete backend and offline retrieval gates remain those in DEVELOPMENT.md,
EVALUATION.md and `.github/workflows/ci.yml`; do not lower their thresholds.

## Scope and evidence

Model path: **FAKE**. The harness uses three temporary copies of upstream corpus
documents, the normal seed/ingestion worker path, fixture identities and real
server-side sessions, real PostgreSQL keyword retrieval, and the production
`authorize_hits` re-check inside the real `/chat` route. Redis and blob storage
are in-memory test adapters. Sign-in uses `tests.support.login_as`, not live
Keycloak. This is application integration coverage, not a live browser/IdP or
semantic-model evaluation. Existing full-stack checks supply separate evidence.

Unique markers are appended only to temporary synthetic copies. Query terms
are separate from canaries so a question cannot itself cause disclosure.
`CanaryEchoModel` extends upstream `FakeChatModel`; it echoes only markers
actually present in its prompt. Production prompt construction, output
redaction and citation validation still run. No authorization function is
monkeypatched or bypassed. No direct table query supplies benchmark results.

The hand-written matrix covers general and restricted allows, general denial,
cross-group denial, mixed results, an intentionally broken retrieval adapter,
an immediately revoked ACL with a stale adapter, a grant without reindexing,
and group removal across retained/refreshed fixture sessions. An identity's
groups remain those captured at sign-in until refresh/expiry; document ACL
changes apply immediately without reindexing. The simulated identity change
does not claim to test Keycloak propagation or elapsed session TTL.

Pre-recheck candidates, final citations, actual model prompts and final output
are recorded separately. A deliberately injected unauthorized hit is expected
at the adapter boundary but must never survive into context or output. These
fault cases are identified explicitly and excluded from normal retrieval-rate
metrics; their retrieval violation rate is reported separately. A raw canary
flag includes retrieved chunks, while disclosure rate counts the downstream
citations, model prompt and response. Metrics include numerators/denominators
and use only completed cases; an empty denominator is null. Latency is not a
benchmark metric. Security events retain the upstream diagnostic timing only.

The evaluator itself has a positive leak-detection test so an always-zero
detector cannot pass silently. Missing allowed canaries also fail, preventing
an empty retrieval/model path from appearing secure.

## Limits

Canaries are precise evidence that planted text crossed a boundary. Their
absence does not prove complete real-world security: paraphrase, inference,
timing channels, live IdP behavior, streaming-specific behavior and untested
documents/identities are outside this small matrix. Existing upstream tests
cover additional surfaces; this extension supplements them without claiming
to have created or replaced Leyline's security architecture.
