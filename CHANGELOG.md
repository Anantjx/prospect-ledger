# Changelog

Notable changes to Prospect Ledger and its inherited baseline.

## Prospect Ledger — 2026-12-06

- Added a product-scoped review board with persistent statuses and operator notes.
- Added shortlist CSV export with opt-out handling.
- Introduced the Prospect Ledger identity and standalone repository.

## [Unreleased] — 2026-11-23

- Conversion of the upstream Harvey/Sellbird codebase (base commit
  `b2123852`) into a fully local, zero-LLM-cost, multi-product AI sales agent
  (EDXSO AI Engineer Intern — Assignment 2).
- Removed the upstream subscription-CLI architecture and every cloud-AI
  reference; all AI inference now goes through a single local Ollama client.
- New dependency set (FastAPI, httpx, pydantic, sentence-transformers,
  beautifulsoup4); licence table in docs/.
- Added `scripts/verify_no_cloud.py` zero-cloud guard, `Makefile`, pack docs
  (PRD, ARCHITECTURE, WORKFLOWS, TASKS, ACCEPTANCE_CHECKLIST).
- Recon recorded in docs/HARVEY_NOTES.md.
