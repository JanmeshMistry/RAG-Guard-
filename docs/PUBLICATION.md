# Publication and provenance

This repository is an attributed research extension of Cyrus's Leyline, imported
from upstream commit `1e859c6388becd741b73ca8b415aec3349c30cc1`.
Its publication history is a logical organization of already completed local
work, reorganized on 2026-12-12. At the owner's request, both author and committer
dates were assigned across 2026-11-16 through 2026-12-11. These are explicitly
backdated publication metadata, not evidence of development on those dates.
It is not the upstream development history. The original execution dates in
the saved evaluation artifacts have not been changed.

The original local validation history remains on the local `master` branch;
the previous six-commit publication is retained locally on
`publication-original-timestamps`. The separate `research-acl` branch organizes
the upstream import, smoke-test retry correction and its regression tests,
local reproduction notes, evaluation scope, harness, tests, inherited container
security maintenance, and research results into 23 commits. The import retains
upstream files; subsequent commits introduce the fork changes separately.
Saved evaluation artifacts retain their original execution times and tested
commit hashes; publication does not relabel old tests as new executions.

All shipped corpus documents, fixture identities, canaries and hard-coded
credential-shaped test values are synthetic demo data. Local PostgreSQL and
Keycloak demo passwords and Azurite's published emulator key are for local
development only. Test redaction fixtures deliberately include fake secrets.
Environment variable names and cloud deployment templates are configuration
interfaces, not deployed credentials. No production organization data is added.

## Evidence included in Git

Selected unchanged Phase 3 outputs under `acl-results/phase3/` include the ACL
JSON/Markdown reports, retrieval JSON/terminal outputs, complete pytest output,
lint/type/frontend command output, and performance NOT RUN explanation. These
are **FAKE** model-path results; hybrid retrieval replays recorded vectors.
The ACL JSON contains synthetic fixture observations, not login cookies or
serialized user sessions. Coverage data, environments, build products, full
baseline/service logs and audit log captures stay local and ignored. Thus links
to baseline_log.txt and other local-only captures require the original local
evidence directory; they are intentionally not published. No performance
measurement or live-model result is supplied.

The full upstream-to-publication patch and pre-push checks are saved locally in
`acl-results/phase4-revised/`. To review using both local repositories, import the exact
upstream object without adding an upstream push remote, then compare:

```powershell
git fetch --no-tags ../leyline-upstream 1e859c6388becd741b73ca8b415aec3349c30cc1
git diff 1e859c6388becd741b73ca8b415aec3349c30cc1 HEAD
git log --format=fuller
```

Push only the publication branch to `main`, not `--all`, `--mirror`, or the old
validation branches. The owner supplied the new destination
`https://github.com/JanmeshMistry/RAG-Guard-.git` and instructed use of
`janmesh008@gmail.com` as the placeholder commit email. No claim is made that
this email is GitHub-verified. No credentials belong in remote URLs or command
arguments. The upstream repository is never a push destination.
