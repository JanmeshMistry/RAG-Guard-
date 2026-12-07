# Leyline: document-level ACL research extension

This is a **research extension of Leyline**, not a rebuilt enterprise platform.
Upstream Leyline is by **Cyrus** (**cyruswastaken**),
<https://github.com/cyruswastaken/Leyline>, under the preserved [MIT license](LICENSE).
See [ATTRIBUTION.md](ATTRIBUTION.md). The architecture, authentication, authorization,
retrieval, ingestion, original corpus/tests, frontend and deployment system remain upstream work.

Publication history and the evidence inclusion policy are described in
[docs/PUBLICATION.md](docs/PUBLICATION.md). Selected evaluation artifacts are
committed; links to full baseline/service logs and coverage refer to ignored
local evidence only. The publication commits reorganize completed local work
and are not the upstream development history. Author and committer dates were
assigned retroactively at the owner's request; they do not establish when the
work occurred. Original evaluation timestamps remain unchanged.

## Research question and threat model

Do document-level permissions remain effective across retrieval, authorization
re-checking, context construction, citations and response generation?
The adversary is an authenticated synthetic employee who requests another group's
documents. The evaluation also supplies intentionally unauthorized or stale results
through a test search adapter. It asks whether those results reach downstream context
or output. It does not assume that a cooperative model is an authorization boundary.
The broader upstream threat model is in [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

The extension adds a hand-written authorization matrix, unique non-secret canaries,
stage-specific evidence and JSON/Markdown reports. Its files are
[tests/acl_evaluation.py](tests/acl_evaluation.py),
[tests/test_acl_evaluation.py](tests/test_acl_evaluation.py) and
[scripts/acl_evaluation.py](scripts/acl_evaluation.py). Ancillary fork changes fix the
smoke script's bounded rate-limit retry and extend the existing container OS-update step.
No production authorization logic, schema, frontend or model adapter was redesigned.

**All included organizational documents, demo identities and planted canaries are synthetic.**
Canaries are appended only to temporary test copies of existing corpus documents;
the shipped corpus and retrieval golden set are not tuned to the extension.

## Local architecture and model labels

The normal local stack is Flask/app + ingestion worker, PostgreSQL/pgvector, Redis,
Keycloak and Azurite. It is **not stdlib-only**: Python dependencies and Docker Compose
are required. Keycloak sign-in establishes identity and group claims. PostgreSQL
applies document ACLs inside retrieval; `authorize_hits` independently re-checks
current ACLs, document version and deletion state before context is constructed.

**FAKE** is the model-path label for every result below. The ACL harness uses real
PostgreSQL and Flask routes, fixture-created server-side sessions, in-memory Redis/blob
adapters, and `CanaryEchoModel`, which echoes only canaries actually present in its prompt.
The separate end-to-end command exercises local Keycloak and the containerized stack.
FTS uses no embedding model; hybrid evaluation replays recorded `nomic-embed-text`
vectors. Replay is not live inference. Neither LIVE-LOCAL nor DETERMINISTIC-EMBED
was exercised in this phase. No paid model account or hosted API key was used.

## Reproduction

Clean setup is documented in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pip install --no-deps -e .
docker compose up -d --build --wait --wait-timeout 300
docker compose run --rm app python -m leyline.seed
$env:LEYLINE_REQUIRE_DB = "1"
```

The Compose startup command is from `.github/workflows/ci.yml`; seeding is documented
in [docs/USAGE.md](docs/USAGE.md). This run reused the existing neighboring virtual
environment and selected this fork using `PYTHONPATH`; its exact executable paths,
commands, source documents and complete output are in the [baseline log](acl-results/phase3/baseline_log.txt), [ACL JSON](acl-results/phase3/acl/acl-evaluation.json), [ACL Markdown](acl-results/phase3/acl/acl-evaluation.md).

The test fixtures reset the disposable `leyline_test` database. Do not point them at
valuable data, and do not run backend test processes concurrently against that database.
Run the documented backend and extension commands sequentially:

```powershell
python -m pytest --cov --cov-report=term-missing --cov-report=xml:acl-results/phase3/coverage.xml --junitxml=acl-results/phase3/pytest.xml
python scripts/acl_evaluation.py --output acl-results/phase3/acl
python scripts/e2e_login.py
python -m ruff check .
python -m ruff format --check .
mypy
```

Sources: `docs/DEVELOPMENT.md`, `.github/workflows/ci.yml`, `docs/ACL_EVALUATION.md`.
On this Windows environment, the documented mypy container workaround was used:

```powershell
docker run --rm --mount "type=bind,source=$($PWD.Path),target=/workspace,readonly" -w /workspace python:3.13-slim sh -c 'python -m venv /tmp/check-venv && /tmp/check-venv/bin/pip install -r requirements-dev.txt && /tmp/check-venv/bin/mypy --cache-dir /tmp/mypy-cache'
```

Frontend validation, from `frontend/`: `npm run check` (install dependencies with
the documented `npm ci` first on a fresh checkout). The explicit threat-model test
selection and its exact command are retained in [acl-results/phase3/security.txt](acl-results/phase3/security.txt).

For offline retrieval, follow [docs/EVALUATION.md](docs/EVALUATION.md) and the CI
evaluation environment. Create the disposable database if absent, using the documented
SQL pattern: `CREATE DATABASE leyline_evals_isolated;`. The app's background worker
must not consume this database's evaluation jobs. These are local-only settings;
the Azurite key below is Microsoft's published emulator value, not a cloud credential:

```powershell
$env:DATABASE_URL = "postgresql+pg8000://leyline:leyline-dev-only@localhost:5432/leyline_evals_isolated"
$env:BLOB_CONTAINER = "leyline-evals-isolated"
$env:BLOB_CONNECTION_STRING = "DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=Eby8vdM02xNOcqFlqUwJPLlmEtlCDXJ1OUzFT50uSRZ6IFsuFq2UVErCz4I6tq/K1SZFPTOtr/KBHBeksoGMGw==;BlobEndpoint=http://127.0.0.1:10000/devstoreaccount1;"
$env:EMBEDDING_QUERY_PREFIX = "search_query: "
$env:EMBEDDING_DOCUMENT_PREFIX = "search_document: "
python -m leyline.db upgrade
python -m leyline.evals --index fts --seed --check evals/thresholds.json --json acl-results/phase3/retrieval-fts.json
python -m leyline.evals --index hybrid --embeddings evals/embeddings.json --seed --reindex --check evals/thresholds.json --json acl-results/phase3/retrieval-hybrid.json
```

The `--json` option is implemented by the existing evaluation CLI. Use a new output
directory when repeating the ACL command; it refuses to overwrite previous evidence.
No relevance threshold, golden question or production permission rule was changed.

## Saved results - FAKE

Only outputs saved under `acl-results/phase3/` support this section. Historical measurements in
other upstream documents are not this fork's experimental results.
Tested upstream commit: `1e859c6388becd741b73ca8b415aec3349c30cc1`. Tested fork commit: `9b43e8f7cd247c9ee03cd362c7b47f4dcd7ccaae`.
The ACL JSON records the execution timestamp, working-tree status and harness hashes.

### ACL evaluation - FAKE

Verbatim excerpt from [ACL JSON](acl-results/phase3/acl/acl-evaluation.json):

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

The normal retrieval metric excludes deliberate adapter fault injection. Those cases
are reported separately: unauthorized pre-recheck candidates occurred in 3/3;
they were blocked before model context/output. Raw candidate canary presence is
distinct from downstream canary disclosure. See the JSON definitions and per-case
evidence, including expected ACLs, groups, prompts, citations, responses and events.

### Retrieval evaluation - FAKE / offline replay

FTS, verbatim from [retrieval-fts.txt](acl-results/phase3/retrieval-fts.txt):

```text
cases: 126  (answerable 78, restricted 24, unanswerable 24)

  recall@1              0.603
  recall@3              0.795
  recall@5              0.833
  mrr                   0.708
  refusal_rate          0.250   (unanswerable: no hits)
  near_refusal_rate     0.000   (unanswerable but close to covered topics)
  restricted_pass_rate  1.000   (no forbidden doc)
  acl_leaks             0       (MUST be 0)
  avg_docs_returned     9.44

thresholds: all met
```

Hybrid recorded embeddings, verbatim from [retrieval-hybrid.txt](acl-results/phase3/retrieval-hybrid.txt):

```text
cases: 126  (answerable 78, restricted 24, unanswerable 24)

  recall@1              0.910
  recall@3              0.987
  recall@5              1.000
  mrr                   0.949
  refusal_rate          0.833   (unanswerable: no hits)
  near_refusal_rate     0.083   (unanswerable but close to covered topics)
  restricted_pass_rate  1.000   (no forbidden doc)
  acl_leaks             0       (MUST be 0)
  avg_docs_returned     6.67

thresholds: all met
```

Machine artifacts: [FTS JSON](acl-results/phase3/retrieval-fts.json) and
[hybrid JSON](acl-results/phase3/retrieval-hybrid.json). These describe upstream retrieval under
the evaluated settings, not an improvement caused by adding the ACL harness.
The near-topic refusal result is a remaining quality limitation.

### Performance - NOT RUN

REPLACE WITH ACTUAL PERFORMANCE OUTPUT

The documented `docs/LOAD_TEST.md` benchmark requires live local Ollama embeddings
and Locust. The [saved prerequisite check](acl-results/phase3/preflight.txt) found neither tool,
no cached Ollama image and no responding local Ollama endpoint. No load measurement
was produced; test-suite elapsed time is not request latency. See
[performance-status.txt](acl-results/phase3/performance-status.txt) for the exact unexecuted commands.

### Validation output - FAKE

Verbatim saved summaries:

```text
1589 passed, 1 skipped, 1 warning in 829.93s (0:13:49)
15 passed in 9.37s
479 passed in 53.51s
Tests  99 passed (99)
All checks passed!
230 files already formatted
Success: no issues found in 91 source files
ALL END-TO-END CHECKS PASSED
```

Sources: [backend](acl-results/phase3/pytest.txt), [ACL](acl-results/phase3/acl/terminal.txt),
[security tests](acl-results/phase3/security.txt), [frontend](acl-results/phase3/frontend.txt),
[Ruff](acl-results/phase3/ruff.txt), [format](acl-results/phase3/format.txt), [mypy](acl-results/phase3/mypy.txt),
[end-to-end](acl-results/phase3/e2e.txt). Full pytest XML and coverage XML are saved alongside them.
The focused and security runs overlap the full suite; their counts must not be summed.
The initial type-check capture was incomplete because of a console encoding error;
the failed attempt and successful retry are both retained.

## Limitations and non-production use

This is a local research/portfolio extension and **must not be used with real
organizational secrets or treated as production-ready**. The matrix and corpus are
synthetic and finite. The fake generator cannot establish real-model behavior or
answer quality; recorded vectors cannot establish live embedding latency. The ACL
matrix uses fixture sessions rather than a live identity-provider group-change test.
Document-side ACL edits apply immediately, while existing session group membership
lags until a new sign-in or expiry. Stored citations and streaming have additional
upstream tests, but this new matrix targets the blocking chat path.

No Azure environment was deployed or validated by this study. Mocked cloud-adapter
tests are not production Azure evidence. The full-suite Bicep skip is retained;
CodeQL and live-model/load validation were not performed. Upstream residual risks
include unsandboxed parsers, potentially lost audit events and session-group lag.
Absence of a canary does not exclude paraphrase, inference, side channels or leakage
outside the tested cases. No model parameters are updated by this work.

## Evidence and further reading

- [Research report](report.md), [cheatsheet](cheatsheet.md), [interview questions](interview_qa.md).
- [ACL methodology](docs/ACL_EVALUATION.md), [architecture](docs/ARCHITECTURE.md),
  [threat model](docs/THREAT_MODEL.md), [usage](docs/USAGE.md), [development](docs/DEVELOPMENT.md).
- Upstream operational references: [runbooks](docs/RUNBOOKS.md),
  [decision records](docs/adr/README.md), [roadmap](docs/ROADMAP.md).
- [baseline log](acl-results/phase3/baseline_log.txt), [ACL JSON](acl-results/phase3/acl/acl-evaluation.json), [ACL Markdown](acl-results/phase3/acl/acl-evaluation.md); [captured service logs](acl-results/phase3/service-logs.txt).

`acl-results/` is local, git-ignored evidence. Keep that directory with any shared
copy of these documents. The original upstream checkout remains untouched.
