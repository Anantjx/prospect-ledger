# Technical overview

Meridian uses FastAPI, SQLite and a persistent worker. Each product has separate prospects and ICP records. Workflow handlers consume a product description, latest product ICP and, where applicable, previously imported local source text. Structured output is validated by Pydantic. Exact signal quotes are checked against the source before storage. The score is deterministic; model text is never a direct score. A pipeline records stage state and resumes completed stages after a retry. Reply classification is separate. Queue entries survive restarts and deterministic tasks are processed even when Ollama is down.

Model requests use the inherited fixed loopback client (`trust_env=False`, no redirect following), structured-output retries and measured inference log rows. Names containing cloud, URLs and registry paths are rejected. Queued workflows validate the installed model list, but there is no server-side attestation of model manifests. The application cannot prove a local server will not make remote requests; verify independently. Embeddings load with `local_files_only=True`, preparation is explicit. The optional public collector is described below. This is a single-user local application without authentication; do not expose it to untrusted networks or browsers.

Hardware recommendation inherits the existing RAM/NVIDIA-VRAM tier heuristic; the extended readiness report attempts to use available memory but does not detect all GPU types. Model licensing and setup: [cost and dependencies](COST_AND_DEPENDENCIES.md); scoring, limitations and setup: [README](../README.md), [limitations](KNOWN_LIMITATIONS.md).

## Current sprint updates

Company facts can be edited separately from product description. Context hashes are attached to profile/ICP output, and the pipeline reuses matching prerequisites. Signal generations retain active/history state, source hashes, relevance and references; unsupported problem quotations produce an `insufficient_evidence` hypothesis. Draft versions and reply reasoning are stored; matching email addresses share opt-outs. These controls do not make the full pipeline atomic across edits or crashes; see limitations.

The optional public collector resolves all addresses and rejects non-global answers, connects to a validated IP, verifies TLS with the original hostname, checks robots on each redirect, limits size and timeouts, and parses HTML with BeautifulSoup. It is **not** a Scrapy or Playwright implementation and does not execute JavaScript. Never rely on it to circumvent access controls. It has not had an independent security review.

## Consistency safeguards

AI persistence checks context, most recent profile/ICP, source content and suppression again under a database write lock after inference. New pipeline runs record context/source/ICP snapshots and reject changed inputs on resume. Previously saved results remain available as history; API results mark mismatched source and ICP associations stale. This does not ensure exactly-once output generation: the pipeline step state is not committed atomically with the workflow result. See known limitations.
