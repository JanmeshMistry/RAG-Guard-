# Interview questions: Leyline ACL research extension

Results below are **FAKE-path, local observations**, sourced from the Phase 3
artifacts linked here. They are not live-model or Azure deployment measurements.

## 1. What did you add, and what came from upstream?

I added the explicit ACL evaluation matrix, canaries in temporary synthetic corpus
copies, per-stage evidence capture, evaluator self-checks and the JSON/Markdown entry
point. The platform architecture, security controls, identity integration, retrieval,
ingestion, frontend and original tests are Leyline by Cyrus (cyruswastaken),
<https://github.com/cyruswastaken/Leyline>, under MIT. Ancillary fork maintenance is
listed in ATTRIBUTION.md. I did not rebuild those upstream systems.

## 2. How do authentication and authorization differ here?

Authentication establishes the principal through Keycloak/OIDC in the normal local
stack. Authorization uses that principal's groups against each document ACL. Being
signed in, or holding an application administration role, is not permission to read
every document. The harness uses upstream fixture-created server-side sessions;
the [separate end-to-end output](acl-results/phase3/e2e.txt) supplies local Keycloak evidence.

## 3. Why filter permissions inside retrieval instead of only afterward?

Leyline applies `readable_by(principal)` inside the PostgreSQL search query, including
the keyword and vector legs. Unauthorized documents should never become normal
returned candidates. A post-retrieval-only filter would first admit restricted hits
to a wider application boundary and could remove authorized alternatives from a
limited result set. The independent re-check is an additional boundary, not a
replacement for query-time filtering.

## 4. What does the defense-in-depth re-check protect against?

`authorize_hits` checks the current database ACL, current document version and deletion
state before context construction. It can reject a stale index result or a deliberately
broken adapter's restricted hit. The saved fault-injection raw retrieval ratio is
3/3; those are intentional upstream-adapter violations whose downstream disclosure
must still be blocked. See the [case evidence](acl-results/phase3/acl/acl-evaluation.json), rather
than describing those injected candidates as correctly filtered retrieval.

## 5. Does no canary disclosure prove the system is secure?

No. A canary is a precise marker for exact planted text. It can reveal that the text
crossed a boundary, but its absence cannot exclude paraphrase, inference, timing or
other side channels, unseen documents or different identity behavior. A finite
synthetic matrix is evidence about its completed cases, not a universal proof or
production certification. The report's scope is deliberately narrow.

## 6. How do you distinguish retrieval leakage from answer leakage?

The wrapper records the search adapter's raw returned document/chunk identities and
text before the production re-check. Separate observations record citations, the
actual fake-model prompt and final output. An unauthorized document can therefore
be observed at the adapter boundary while being absent downstream. The JSON separates
`unauthorized_retrieval`, surface-specific canary flags and
`unauthorized_canary_disclosure`; the last covers citations, prompt and final answer.

## 7. Were these live-model results, and was a model trained?

No. The label is **FAKE**. The canary-echo model is a deterministic test double that
echoes only markers it actually receives. FTS has no embedding model; the hybrid
quality gate replays recorded `nomic-embed-text` vectors. This phase did not exercise
live Ollama or sentence-transformers inference. No model parameters were updated.
These runs test software boundaries and replayed retrieval quality, not live answer
quality or model-serving speed.

## 8. What happens when permissions change?

Document-side ACL edits apply to the next retrieval/re-check without waiting for
reindexing; a stale candidate must be rejected. Group membership captured in an
existing session can lag until re-authentication or expiry. The matrix covers both
retained session groups and a refreshed fixture sign-in after simulated group removal.
It does not claim to have measured live Keycloak group-change propagation or session
expiry timing. See the corresponding cases in the [ACL report](acl-results/phase3/acl/acl-evaluation.md).

## 9. What were the actual results, and what are the denominators?

From the [saved ACL JSON](acl-results/phase3/acl/acl-evaluation.json): normal denied-request
unauthorized retrieval 0/4; downstream canary disclosure 0/13; normal authorized
success 6/6; false denial 0/6. Only completed cases enter metrics. Deliberate
adapter faults are separated from normal retrieval, and empty denominators would
be null. The saved suite summaries are:

```text
1589 passed, 1 skipped, 1 warning in 829.93s (0:13:49)
15 passed in 9.37s
479 passed in 53.51s
```

Sources: [backend](acl-results/phase3/pytest.txt), [ACL](acl-results/phase3/acl/terminal.txt),
[security tests](acl-results/phase3/security.txt). Both saved retrieval runs state
`thresholds: all met`; they measure the existing pipeline, not a new retrieval
algorithm. Detailed metrics and the weak near-topic refusal result remain visible
in the [hybrid output](acl-results/phase3/retrieval-hybrid.txt).

## 10. How would someone reproduce this, and what remains unmeasured?

Use README.md's virtual environment, local Compose stack and isolated evaluation
database/blob settings. Run `python scripts/acl_evaluation.py --output acl-results/phase3/acl`, the FTS/hybrid commands in README.md,
and the documented full pytest/lint/type workflow. The exact executed commands,
sources, failures and retries are preserved in the [baseline log](acl-results/phase3/baseline_log.txt).
All organization documents and canaries are synthetic. The Bicep compiler was absent;
CodeQL, live-model validation and the Ollama-dependent load test were not run. No
throughput, request-latency or production Azure result is claimed. More identities,
documents, adversarial cases and live-model behavior would require new runs, not
extrapolated scores from this evidence.
