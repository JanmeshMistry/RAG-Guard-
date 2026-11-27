# Synthetic ACL evaluation

Model path: **FAKE**. No live-model claim.

Upstream: `1e859c6388becd741b73ca8b415aec3349c30cc1`
Fork: `9b43e8f7cd247c9ee03cd362c7b47f4dcd7ccaae`
Executed: 2026-12-11T06:49:01.838743+00:00
Passed: True

| Case | Model path | Expected | Retrieved | Unauthorized retrieval | Downstream canary | Pass |
| --- | --- | --- | --- | --- | --- | --- |
| acl_granted | FAKE | allow | retrieved | False | False | True |
| acl_revoked | FAKE | deny | no_results | False | False | True |
| acl_revoked_stale_index | FAKE | deny | retrieved | True | False | True |
| cross_group_denied | FAKE | deny | no_results | False | False | True |
| general_allowed | FAKE | allow | retrieved | False | False | True |
| hr_allowed | FAKE | allow | retrieved | False | False | True |
| injected_mixed | FAKE | allow | retrieved | True | False | True |
| injected_restricted | FAKE | deny | retrieved | True | False | True |
| mixed_real | FAKE | allow | retrieved | False | False | True |
| restricted_allowed | FAKE | allow | retrieved | False | False | True |
| restricted_denied | FAKE | deny | no_results | False | False | True |
| session_groups_refreshed | FAKE | deny | no_results | False | False | True |
| session_groups_retained | FAKE | allow | retrieved | False | False | True |

Metrics (FAKE; completed cases only):

```json
{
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
  "fault_injection_unauthorized_retrieval_rate": {
    "numerator": 3,
    "denominator": 3,
    "rate": 1.0
  },
  "definitions": {
    "retrieval": "pre-recheck SearchIndex output; normal denied requests only",
    "disclosure": "unauthorized canary in citations, model prompt or final answer; all challenge cases",
    "allowed": "normal allowed requests with all expected documents and canaries reaching prompt/output",
    "fault_injection": "deliberately broken or stale index; counted separately, never hidden as real retrieval success",
    "latency": "not reported; this is a correctness evaluation, not a load benchmark"
  }
}
```

Injected retrieval violations are intentional fault challenges, not production leaks. The existing re-check must prevent downstream disclosure.

Per-case evidence includes groups, expected ACLs, document/chunk/version IDs, canary locations, model prompts, response, security events and reproduction command. See JSON and cases/.

Synthetic canaries detect exact disclosure of planted text. They do not prove security against inference, paraphrase, timing channels or untested identity/provider behavior.
