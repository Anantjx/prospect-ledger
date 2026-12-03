# Known limitations and submission status

**Not submission-ready.** The required genuine offline model acceptance, network observation, recording and fork remain outstanding. Model responses can hallucinate; review all outputs and never treat hypotheses as verified facts.

## Outstanding engineering gaps

- Public research is a bounded single-page HTTP/BeautifulSoup collector, not Scrapy or Playwright. Dynamic rendering, crawler concurrency and browser-subrequest protection are missing. DNS rebinding protection is implemented through IP pinning but has not had a security review or real-world integration test. Access failures and redirects are conservative. Use imported permitted text when collection fails.
- Pipeline reuse is context-hash-based, but there is no atomic snapshot spanning all stages, no complete idempotency after a process dies between an output commit and its stage commit, and no robust protection against concurrent context/source edits during inference. A slow model task occupies the worker and may delay later deterministic tasks. Temporary Ollama errors use bounded backoff; other non-validation failures still use inherited retry behavior.
- Fresh ICP and evidence associations are recorded for newly generated results, but legacy data may lack hashes. Latest scores and draft displays can still include stale historical records; inspect their associations before use. Editing company context invalidates active signals, but not every old downstream record is automatically suppressed. AI research facts and draft claims are not independently verified.
- Suppression is shared by matching email addresses, not by fuzzy company/name identity; missing or inconsistent addresses require manual handling.
- Ollama model-list checks reject missing and cloud-named selections for queued tasks, but do not prove custom model manifests or Ollama server cannot delegate externally. Configure Ollama cloud-disable controls, inspect models and independently monitor traffic. The embedding cache revision is unpinned, missing-cache readiness is not yet checked by the dashboard.
- Hardware detail detection is best effort, not comprehensive; recommendations should not be treated as guarantees. UI lacks full model selection, full dashboard metrics, comprehensive search/sort/filter, a dedicated evidence graph and exhaustive accessibility/browser testing. Frontend tests cover only selected behaviors; `lint` is TypeScript checking, not a linter.
- Acceptance script tests several safeguards and expected rankings but not all personalization quality, queue/restart behavior or network isolation automatically. It may fail on real models. No measured classification accuracy or latency is claimed. Python dependencies are ranged, not locked; transitive licences and Python vulnerability advisories are not fully audited.
- API is single-user with no authentication/CSRF protection. Use loopback and a trusted browser only. No automated email sending exists.

## Seven deliverables

1. Working application: **partial**, real model behavior unverified.
2. GitHub fork: **operator action**, current repository is not a fork; see [provenance](PROVENANCE.md).
3. Recording: **pending**; script provided.
4. Technical overview: **provided**, with above caveats.
5. Cost and dependencies: **partial**, transitive inventory and exact model revisions unverified.
6. Test evidence: **partial**, automated mock results only; real inference, screenshots, disconnected traffic and failure/restart evidence pending.
7. Known limitations: **provided** here.

### Latest sprint notes

Inference now rechecks context, profile, ICP, source text and opt-out immediately before persistence, and pipeline retries reject changed snapshots. Page writes and result persistence use a SQLite writer lock. These are meaningful safeguards but do not close every crash window: pipeline stage completion and its generated output still commit separately; an interrupted worker can generate duplicates. Existing imported pages or legacy outputs can lack version metadata. Draft copy/export rechecks source, ICP and opt-out through the backend; a user can still manually copy displayed text, so this is not a communication enforcement boundary. Source quotation verification does not prove generated statements are true. Some stale or legacy score inputs are still supported to preserve existing behavior.

Scrapy and Playwright remain unimplemented: the one-page collector is not equivalent to JS-rendered collection. There is no comprehensive security review. The local Ollama endpoint and cloud-name checks cannot enforce server-side cloud disabling or attest a custom model; this remains a mandatory independent operator verification. Offline acceptance, network capture and screenshots remain pending. The full dependency audit found three unresolved soupsieve advisories; see [dependency audit](DEPENDENCY_AUDIT.md). The requested complete premium UI remains partial despite search, sorting, draft review and the new logo.
