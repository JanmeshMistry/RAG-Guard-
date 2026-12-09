# Leyline ACL research extension - cheatsheet

**Upstream:** Cyrus / cyruswastaken, <https://github.com/cyruswastaken/Leyline>, MIT.
The platform and controls are upstream; the contribution is the ACL matrix, canaries,
stage-specific evidence, reports and focused tests. All documents/canaries are synthetic.

**Architecture/data flow:** Keycloak → group-bearing Redis session → Flask chat →
PostgreSQL ACL-filtered retrieval → current ACL/version/deletion re-check → bounded
context → model → validated citations and response. Ingestion: upload → Azurite →
worker → indexed PostgreSQL chunks. App roles are not document read permissions.

**Model path: FAKE.** ACL tests use fixture sessions, real PostgreSQL and a canary-echo
test model. Hybrid replay uses recorded vectors, not live inference. The separate
end-to-end check uses local Keycloak. This is not stdlib-only; use a Python virtual
environment and the documented Compose stack.

**Baseline:** `docker compose up -d --build --wait --wait-timeout 300`;
`docker compose run --rm app python -m leyline.seed`; `pytest --cov`;
`python scripts/e2e_login.py`; `ruff check .`; `ruff format --check .`; `mypy`.
From `frontend/`: `npm run check`. Sources: DEVELOPMENT.md, USAGE.md and CI.
Windows mypy fallback and full captured commands: [README](README.md).

**Exact evaluation commands:** use README's isolated database/blob environment;
test fixtures reset `leyline_test`. Use a new ACL output directory on rerun.

```powershell
python scripts/acl_evaluation.py --output acl-results/phase3/acl
python -m leyline.db upgrade
python -m leyline.evals --index fts --seed --check evals/thresholds.json --json acl-results/phase3/retrieval-fts.json
python -m leyline.evals --index hybrid --embeddings evals/embeddings.json --seed --reindex --check evals/thresholds.json --json acl-results/phase3/retrieval-hybrid.json
```

Sources: `docs/ACL_EVALUATION.md`, `docs/EVALUATION.md`, `.github/workflows/ci.yml`.

**Real saved outcomes (FAKE):** ACL unauthorized retrieval 0/4; downstream canary
disclosure 0/13; authorized success 6/6; false denial 0/6. Intentional bad/stale
adapter violations 3/3, blocked downstream. Full suite: `1589 passed, 1 skipped, 1 warning in 829.93s (0:13:49)`.
Focused: `15 passed in 9.37s`. [ACL evidence](acl-results/phase3/acl/acl-evaluation.json).
Verbatim selected [hybrid replay results](acl-results/phase3/retrieval-hybrid.txt):

```text
  recall@5              1.000
  mrr                   0.949
  near_refusal_rate     0.083   (unanswerable but close to covered topics)
  restricted_pass_rate  1.000   (no forbidden doc)
  acl_leaks             0       (MUST be 0)
```

**Limits:** finite synthetic matrix; fake model; local Docker; session-group lag;
no production Azure claim; Bicep skipped; CodeQL and live-model checks unrun.
Canary non-disclosure is not proof of complete security. Load test NOT RUN;
REPLACE WITH ACTUAL PERFORMANCE OUTPUT. No performance figures are claimed.
