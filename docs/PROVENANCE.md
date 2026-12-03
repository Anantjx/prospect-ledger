# Provenance and contributions

The baseline commit `6a323a10785777249368852c0361e37f2b20db32` contained a local Harvey conversion nested in a subdirectory. The GitHub API reports this repository is not a fork. The inherited NOTICE identifies Harvey/Sellbird by Ethan Rogers and contributors, licensed AGPL-3.0-only since 0.4.0 and earlier MIT material; the cited upstream commit exists, but the local Git history and claimed tag do not establish ancestry. Notices and original history are preserved. Upstream repository currently redirects to Sellbird and reports AGPL-3.0. Do not claim GitHub fork status for this repo.

Inherited: local Ollama client and logging, SQLite schema, queue, deterministic scoring, prospect CSV/page import, hardware tiering, local embeddings, tests and historical smoke evidence. This sprint: normalize project to root; structured workflow handlers; quote validation at signal persistence; product-scoped pipeline, retries and activity endpoints; local-only embedding loading and explicit preparation; initial React workspace; sample data and acceptance tooling; documentation and tests. These are development contributions, not proof that the assignment has been completed. AI-assisted coding was used.

To meet the assignment's fork requirement, the operator should use GitHub's Fork button on the official upstream repository, verify the GitHub fork relationship and applicable licence, then carefully transfer this reviewed branch as appropriate while preserving attribution/history. This is not performed here; no branch was pushed to another repository.

## Operator transfer procedure

1. Open https://github.com/ethanplusai/harvey (currently redirects to the official Sellbird repository) and use GitHub **Fork** into an account where you have permission. Confirm the new repository page and GitHub API report `isFork: true` and the correct parent.
2. Clone that fork locally; retain its upstream history, AGPL licence and MIT notices. Do not overwrite or force-push the existing repository.
3. Review this branch and transfer the implementation as an attributable patch or cherry-picked changes on a new branch in the fork, resolving conflicts without deleting upstream attribution. Since the snapshot history does not establish common ancestry, this may require manual reconciliation. Commit the combined work with accurate provenance.
4. Push that new branch to the genuine fork and open a review there. Re-run tests and acceptance on the actual forked code. Do not claim the current snapshot is already a fork.
