# Provenance and contributions

[`Anantjx/prospect-ledger`](https://github.com/Anantjx/prospect-ledger) is a standalone repository derived from Meridian. Its base is commit [`4cf3f94`](https://github.com/Anantjx/harvey-sales-workspace/commit/4cf3f943c5d0c3d1357ed81d621bef20bc44850d) in `Anantjx/harvey-sales-workspace`, which added onboarding, model status, queue counts and scoped pipeline progress to [Sharon-Davasia's Assignment 2 implementation](https://github.com/Sharon-Davasia/Assignment-2-Harvey-AI-Sales-Agent). Prospect Ledger adds its own branding, review board, persistent operator notes and review statuses, and product-scoped shortlist exports that exclude opt-outs.

Sharon-Davasia's repository imported a local Harvey conversion in baseline commit `6a323a10785777249368852c0361e37f2b20db32`, rather than forking the official Harvey repository on GitHub. The inherited [NOTICE](../NOTICE) identifies Harvey/Sellbird by Ethan Rogers and contributors, licensed AGPL-3.0-only since 0.4.0 with earlier MIT material. The upstream commit cited there exists, but the imported Git history does not establish ancestry. The notices and repository history are preserved.

The imported baseline supplied the local Ollama client and logging, SQLite schema, queue, deterministic scoring, prospect CSV/page import, hardware tiering, local embeddings, tests and historical smoke evidence. Sharon-Davasia's assignment added structured workflows, quote validation, product-scoped pipelines, retries and activity endpoints, local-only embedding loading, a React workspace, synthetic samples and acceptance tooling.

The original assignment called for a direct Harvey/Sellbird fork. This repository preserves the imported project history and credits but has no GitHub fork relationship.
