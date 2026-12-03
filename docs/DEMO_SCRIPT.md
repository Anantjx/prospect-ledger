# Demo script — recording pending

Use a machine with prepared models; do not fabricate output. Allow 5–10 minutes depending on real inference speed. Show actual errors if a stage fails.

1. Show `ollama list`, hardware/status and model setup; explain CPU-only operation and assumptions (1 min).
2. Create product and queue profile and product-specific ICP; wait for actual completion in Activity (1 min).
3. Import the labelled synthetic CSV and local page text; select a prospect and run research and buying signals; inspect quotes against the source (1 min).
4. Run a problem statement, deterministic score and draft; explain missing components and human review, and do not send email (1–2 min).
5. Classify a sample reply and inspect queue and real inference log model, local endpoint, timing and tokens (1 min).
6. Disconnect external connectivity, retain loopback, run `.\.venv\Scripts\python.exe scripts\offline_acceptance.py --output .\acceptance-output` with OS-level traffic capture; show report and independently establish no remote traffic. If it fails, disclose failure (2–3 min).
7. Stop Ollama, queue a model task, import a CSV while stopped, restart and show whether the queue resumes; record actual outcome (1 min).

No screenshots or video were recorded in the implementation environment.
