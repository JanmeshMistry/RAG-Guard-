# Attribution

Upstream: **Leyline**, by **Cyrus** (GitHub **cyruswastaken**).
Source: https://github.com/cyruswastaken/Leyline
Snapshot: `1e859c6388becd741b73ca8b415aec3349c30cc1`.
The MIT license and original copyright are preserved in LICENSE.

The architecture, authentication, authorization, retrieval, ingestion, model
ports, database schema, frontend, deployment system, corpus, existing tests
and existing documentation are upstream work. They are not claimed as the
fork author's contribution.

Fork contributions: bounded retries for the final document-list call in the
upstream smoke-test script, six regression tests, two local validation notes,
an OS security-update list covering the inherited glibc/OpenSSL scan findings,
and a synthetic ACL evaluation matrix with canaries, stage-specific evidence,
JSON/Markdown reports and focused tests. The harness reuses upstream fixtures
and production authorization boundaries. No production authorization change
is intended. All new evaluation results are labelled FAKE; no paid API is used.
