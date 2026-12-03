# Cost and dependencies

Inference is intended for local Ollama, without paid inference API, token billing, paid enrichment or coding-agent subscription at runtime. Hardware, electricity, downloads and storage are real costs. Optional single-page public research requires internet access; dynamic browser collection is not implemented. No complete outbound traffic audit has yet been performed.

| Component | Role | Licence |
|---|---|---|
| Qwen3 | Suggested local text models | Apache-2.0 for recommended open weights; inspect the exact model manifest and model card |
| sentence-transformers/all-MiniLM-L6-v2 | Local embeddings | Apache-2.0, model card licence; exact cached revision is not pinned or verified |
| Ollama | Local model server | MIT |
| FastAPI / Pydantic | API / validation | MIT |
| HTTPX / Uvicorn / Starlette | HTTP client / server | BSD-3-Clause |
| sentence-transformers / transformers | Embedding runtime | Apache-2.0 |
| PyTorch | Tensor runtime | BSD-3-Clause |
| Beautiful Soup | Installed parser; collection not implemented | MIT |
| React | Interface | MIT |
| Vite | Build tool | MIT |
| TypeScript | Type checking | Apache-2.0 |

Dependency ranges are not locked for Python, and the installed transitive dependency and licence inventory has not been independently verified. Node resolution is locked in `frontend/package-lock.json`. Downloads may be substantial (especially PyTorch and model weights); sizes and memory depend on chosen builds and quantization.

Update: the optional HTTP collector uses Python standard-library networking and BeautifulSoup; Scrapy and Playwright are not installed or implemented. New development-only UI test dependencies include Vitest, jsdom and Testing Library; inspect the lockfile and installed licence metadata for exact transitive versions. This inventory is not an exhaustive legal audit.

The Python environment now includes Sentence Transformers 5.x (manifest range) and a compatible transformers dependency, but is not locked. See [dependency audit](DEPENDENCY_AUDIT.md) for exact inspected versions, unresolved advisories and scope.
