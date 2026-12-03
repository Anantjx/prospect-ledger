# Final acceptance checklist

- [ ] Verify local Ollama installation, model identity/digest, and set `OLLAMA_NO_CLOUD=1` in the **Ollama server process environment**; restart Ollama and verify its log says cloud disabled. See [Ollama FAQ](https://github.com/ollama/ollama/blob/main/docs/faq.mdx).
- [ ] Prepare the embedding cache online; disconnect external internet but retain loopback.
- [ ] Capture outbound traffic independently for the whole host including Ollama and child processes. Record capture scope, firewall rules and process identification; do not infer this from the application log.
- [ ] Run `.\.venv\Scripts\python.exe scripts\offline_acceptance.py --output .\acceptance-output` from the repository root. Preserve the report and traffic evidence. The script does not verify disconnection.
- [ ] Review all eight real outputs, evidence quotations, classifications and both product rankings; investigate failures rather than treating mocks as proof.
- [ ] Stop Ollama, queue an AI operation and import CSV or score deterministic inputs; verify pending and deterministic states. Restart and confirm the queued task completes; preserve logs.
- [ ] Record the actual 5–10 minute demonstration, including offline and failure handling.
- [ ] Establish a genuine upstream GitHub fork and preserve attribution; see [provenance](PROVENANCE.md).

No item above is claimed as passed in the coding sandbox.
