# Provenance and contributions

[`Anantjx/harvey-sales-workspace`](https://github.com/Anantjx/harvey-sales-workspace) is a GitHub fork of [`Sharon-Davasia/Assignment-2-Harvey-AI-Sales-Agent`](https://github.com/Sharon-Davasia/Assignment-2-Harvey-AI-Sales-Agent), based on commit `41f76f651e1be5b848f1a3e5f288cd1627d9c62b`. The fork adds onboarding, local model status, queue counts and product-scoped pipeline progress to the dashboard.

Sharon-Davasia's repository imported a local Harvey conversion in baseline commit `6a323a10785777249368852c0361e37f2b20db32`, rather than forking the official Harvey repository on GitHub. The inherited [NOTICE](../NOTICE) identifies Harvey/Sellbird by Ethan Rogers and contributors, licensed AGPL-3.0-only since 0.4.0 with earlier MIT material. The upstream commit cited there exists, but the imported Git history does not establish ancestry. The notices and repository history are preserved.

The imported baseline supplied the local Ollama client and logging, SQLite schema, queue, deterministic scoring, prospect CSV/page import, hardware tiering, local embeddings, tests and historical smoke evidence. Sharon-Davasia's assignment added structured workflows, quote validation, product-scoped pipelines, retries and activity endpoints, local-only embedding loading, a React workspace, synthetic samples and acceptance tooling.

## Direct Harvey/Sellbird fork for the assignment

1. Open https://github.com/ethanplusai/harvey (currently redirects to the official Sellbird repository) and use GitHub **Fork** into an account where you have permission. Confirm the new repository page and GitHub API report `isFork: true` and the correct parent.
2. Clone that fork locally; retain its upstream history, AGPL licence and MIT notices. Do not overwrite or force-push the existing repository.
3. Review this branch and transfer the implementation as an attributable patch or cherry-picked changes on a new branch in the fork, resolving conflicts without deleting upstream attribution. Since the snapshot history does not establish common ancestry, this may require manual reconciliation. Commit the combined work with accurate provenance.
4. Push that new branch to the direct Harvey/Sellbird fork and open a review there. Re-run tests and acceptance on the transferred code.
