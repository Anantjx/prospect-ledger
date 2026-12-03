<div align="center">
  <img src="frontend/public/meridian.svg" width="76" alt="Meridian logo" />
  <h1>Meridian</h1>
  <p><strong>Local Sales Intelligence</strong></p>
  <p>Research intelligently. Qualify precisely.</p>
  <p>Private by architecture. Intelligent by design.</p>
  <p>
    <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-334155?style=flat-square&logo=python&logoColor=white" />
    <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-167D64?style=flat-square&logo=fastapi&logoColor=white" />
    <img alt="React" src="https://img.shields.io/badge/React-18-334155?style=flat-square&logo=react&logoColor=white" />
    <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-334155?style=flat-square&logo=typescript&logoColor=white" />
    <img alt="Ollama" src="https://img.shields.io/badge/Ollama-Local%20inference-167D64?style=flat-square" />
    <img alt="SQLite" src="https://img.shields.io/badge/SQLite-Local%20storage-334155?style=flat-square&logo=sqlite&logoColor=white" />
    <img alt="AGPL-3.0-only" src="https://img.shields.io/badge/License-AGPL--3.0--only-64748B?style=flat-square" />
  </p>
  <p><a href="#quick-start">Quick start</a> · <a href="#system-architecture">Architecture</a> · <a href="#sales-workflow">Workflow</a> · <a href="#offline-acceptance">Offline acceptance</a> · <a href="#verification-and-evidence">Evidence</a></p>
  <p>EDXSO AI Engineer Intern — Assignment 2: Harvey AI Sales Agent</p>
</div>

---

## Overview

I extended an existing local conversion of the [Harvey open-source sales agent](https://github.com/ethanplusai/harvey) into Meridian, a product-specific sales intelligence workspace. The goal is to connect a business's product context to the prospect evidence it already has, identify relevant buying signals, prioritize prospects and produce human-reviewed outreach drafts without relying on hosted language-model inference.

Rather than treating sales intelligence as a single email-generation prompt, Meridian separates business understanding, ideal customer profiling, research, qualification, scoring and communication into inspectable stages. It combines a locally hosted model, semantic embeddings, deterministic scoring, persistent storage and an integrated dashboard.

> **Current status — development prototype.** The application has been launched on Windows, with a locally imported Qwen3.5 model running through portable Ollama. Direct structured-profile generation passed schema validation. Initial integrated profile requests returned invalid JSON; a targeted structured-generation correction was prepared locally. Successful execution of that correction through the full application, all eight disconnected workflows, queue recovery and the required fork/recording are not yet established by the available evidence. See [verification](#verification-and-evidence) and [known limitations](docs/KNOWN_LIMITATIONS.md).

## Contents

- [Problem and approach](#problem-and-approach)
- [Upstream and engineering contributions](#upstream-and-engineering-contributions)
- [Product experience](#product-experience)
- [System architecture](#system-architecture)
- [Sales workflow](#sales-workflow)
- [Multi-product intelligence and scoring](#multi-product-intelligence-and-scoring)
- [Local inference and hardware](#local-inference-and-hardware)
- [Technology stack](#technology-stack)
- [Quick start](#quick-start)
- [Using Meridian](#using-meridian)
- [Offline acceptance](#offline-acceptance)
- [Verification and evidence](#verification-and-evidence)
- [Security, cost and limitations](#security-cost-and-limitations)
- [Repository structure](#repository-structure)
- [Assignment deliverables](#assignment-deliverables)
- [License and attribution](#license-and-attribution)

## Problem and approach

Sales teams must make decisions with incomplete, fragmented prospect information. A generic generated email can sound persuasive while overlooking whether the product is actually relevant, whether a buying signal is supported or whether the recipient should be contacted at all.

I designed the extension around an **evidence-to-outreach pipeline**, with each product maintaining its own context and ideal customer profile (ICP). Meridian uses locally supplied company information and prospect data, assesses the available evidence, computes an explainable score and drafts outreach for review. Reply classification closes the workflow without automatically sending messages.

| Design principle | Implementation |
| --- | --- |
| Local-first AI | Ollama on a fixed loopback endpoint; cached local Sentence Transformer embeddings. |
| Product specificity | Independent product descriptions, profiles, ICPs and product-owned prospect records. |
| Evidence before interpretation | Stored source text, quotation checks, relevance and uncertainty indicators. |
| Explainable qualification | Deterministic weighted scoring with missing-component and partial-score indicators. |
| Recoverable execution | Persistent SQLite queue, stage tracking and bounded retries for local model failures. |
| Human oversight | Draft editing, copying and export; reply classification and basic opt-out suppression. |

A matching excerpt establishes textual provenance, not independent factual truth. Model interpretations and draft claims require review.

## Upstream and engineering contributions

This assignment explicitly calls for extending Harvey. The imported baseline already provided the local inference client, SQLite foundation, task queue, prospect imports, hardware detection, embedding support, scoring and historical tests. I retained those components rather than presenting inherited work as an original implementation.

The extension adds or materially develops:

- Product-scoped business profile, ICP, research, signal, problem, email and reply workflows.
- Connected pipeline orchestration, prerequisite reuse, snapshot checks and task history.
- Context fingerprints, source associations, draft versioning and stale-result indicators.
- Evidence validation, grounding indicators and basic email-address-based opt-out safeguards.
- A bounded, opt-in HTML collection path, separate from inference.
- An original React workspace, product context editing, prospect search/filter/sort and outreach review.
- Local model preparation, Windows setup, integrated acceptance tooling and automated regressions.

The original imported snapshot is commit `6a323a10785777249368852c0361e37f2b20db32`; the reviewed implementation sprint is commit `106880a8402919d3afb6721fc8ead032e309e2e9`. AI-assisted development was used. See [provenance and fork instructions](docs/PROVENANCE.md) for the inherited contributions, attribution and transfer procedure. **The current repository is an imported snapshot, not a verified GitHub fork.**

## Product experience

<img src="docs/images/meridian-overview.webp" alt="Meridian overview running on Windows, showing local Ollama availability and an empty initial workspace" width="100%" />

*Actual application screenshot from the initial Windows startup, 3 December 2026. The empty counters are real initial state; the screenshot is not evidence of completed AI workflows.*

| Workspace | Purpose |
| --- | --- |
| Overview | Workspace counts, Ollama state and expandable readiness information. |
| Products | Create/select products, edit company context, generate profiles and ICP versions. |
| Prospects | Import CSV data, attach previously collected evidence, optionally collect a public HTML page, search/filter/sort records. |
| Intelligence | Run individual workflows or the connected pipeline; inspect research, signals, problems and scores. |
| Outreach | Generate, review, edit, copy or export local email drafts and inspect draft history. |
| Replies | Classify sample replies, inspect reasoning and record opt-outs where applicable. |
| Activity | Inspect persisted tasks, pipeline stages, model calls, latency, token measurements and errors. |

The interface is intentionally local-first: application assets are bundled, not fetched from a CDN during use. The README technology badges above are GitHub presentation assets only, not application runtime dependencies.

## System architecture

```mermaid
flowchart TD
    U[Operator] --> UI[React and TypeScript workspace]
    UI -->|Local REST /api| API[FastAPI]
    API --> DB[(SQLite)]
    API --> Q[Persistent task queue]
    Q --> W[Product-scoped workflow engine]
    W --> L[Local Ollama client]
    L -->|127.0.0.1:11434| M[Installed local model]
    W --> DB
    API --> I[CSV and local text import]
    I --> DB
    API --> R[Opt-in public HTML collection]
    R -->|Permitted public pages| WEB[Public web]
    R --> DB
    Q --> S[Deterministic qualification scoring]
    S --> E[Cached Sentence Transformer]
    S --> DB
    L --> LOG[Inference activity]
    LOG --> DB
```

External web collection and model inference are independent paths. Public research is optional and requires internet access; the local AI workflows consume stored data rather than fetching live pages. The inference client ignores proxy environment settings and does not follow redirects. A fixed local endpoint alone does not establish that a model server cannot delegate elsewhere, so the server's cloud setting and outbound traffic must also be checked.

### Persistence and orchestration

SQLite stores products, business profiles, ICP versions, prospects, research records, signals, problem statements, scores, emails, replies, pipeline runs/steps, inference logs and queued tasks. The default database is `data/harvey.db`; use `DB_PATH` to select a separate database.

The worker executes queued tasks and records outcomes. The connected pipeline can reuse compatible profile/ICP prerequisites. Context, ICP, prospect-source and opt-out checks reduce the risk of persisting outdated results. There is no complete exactly-once guarantee across process crashes: workflow output and stage completion are not committed atomically in every case.

Read the [technical overview](docs/TECHNICAL_OVERVIEW.md) for implementation details.

## Sales workflow

```mermaid
flowchart LR
    A[Company and product context] --> B[Business profile]
    B --> C[Product ICP]
    C --> D[Local prospect evidence and research]
    D --> E[Buying signals]
    E --> F[Problem hypothesis]
    F --> G[Prospect score]
    G --> H[Email draft]
    H -. Human review and supplied reply .-> I[Reply classification]
```

All eight assignment workflows are represented by integrated backend handlers and the application UI. Full real-model disconnected acceptance remains to be demonstrated.

| # | Workflow | Output and safeguards |
| ---: | --- | --- |
| 1 | Business profile | Structured supplied facts, overview, products, market, value proposition, assumptions and missing information. |
| 2 | Product-specific ICP | Industries, buyer roles, company-size bounds, pain points, triggers and qualification/disqualification criteria. |
| 3 | Prospect research | Local source facts, summary, interpretation and missing information. |
| 4 | Buying-signal classification | Signal type, matched source excerpt, relevance and estimated confidence. |
| 5 | Problem statement | Evidence-linked potential business problem, product relevance and uncertainty; unsupported hypotheses are labelled. |
| 6 | Personalised email | Subject, body, rationale and supporting excerpts; draft-only review and export. |
| 7 | Prospect scoring | Local embedding-based ICP similarity and deterministic weighted components. |
| 8 | Reply classification | Label, reasoning, excerpt, estimated confidence and next action; basic opt-out handling. |

Reply classification is separate from the seven-stage connected pipeline. A generated outreach draft is never automatically sent by Meridian.

### Public research and local data

The current collector handles a single permitted public HTML page with BeautifulSoup. It checks robots rules, URL/redirect safety and public IP addresses, pins validated connections, and applies limits and timeouts. It does not bypass paywalls or logins. Scrapy and Playwright are prescribed in the PDF but are **not implemented** in this version; dynamic pages are unsupported. Previously downloaded text and CSV imports remain usable without internet access.

## Multi-product intelligence and scoring

The same company can be imported separately under different products, each with its own ICP, source context and scores. There is no shared canonical prospect entity. This is a product-owned record model, not a globally deduplicated CRM. A prospect that fits an inventory product need not fit an engineering recruitment product.

The inherited qualification formula is preserved:

```text
Qualification score (0–100) =
    0.35 × ICP similarity
  + 0.35 × Buying-signal score
  + 0.15 × Company-size fit
  + 0.15 × Buyer-title fit
```

| Component | Weight | Basis |
| --- | ---: | --- |
| ICP similarity | 35% | Cosine similarity of local embeddings, mapped into the scoring range. |
| Buying signals | 35% | Deterministic weighting of supported signal categories and confidence. |
| Company-size fit | 15% | Comparison with the selected product's ICP size bounds. |
| Buyer-title fit | 15% | Comparison with the ICP's target buyer roles. |

Missing components contribute zero and are identified as missing; the remaining weights are not silently renormalized. A partial score is not proof of poor fit. Scores can be affected by model classification and source quality, so deterministic aggregation is not a guarantee of objective sales predictions. See [scoring.py](app/scoring.py) and [batch.py](app/batch.py).

## Local inference and hardware

All application model requests are routed through [llm_client.py](app/llm_client.py) to `http://127.0.0.1:11434`. Pydantic schemas validate generated JSON. The local client distinguishes unavailable server, timeout, missing model and invalid structured output. Inference records include the model, local host, task, measured latency, token counts and status.

The Windows diagnostic used an imported Qwen3.5 4B GGUF. The successful direct schema request used `think: false`, a 4,096-token context, a 1,024-token generation cap and temperature zero. It generated 261 tokens and stopped normally. Initial application calls instead consumed almost the entire context and failed validation. A targeted local correction adds the generation cap and concise JSON instruction to structured requests; the actual application-path result must still be checked. Longer downstream schemas may require a different output budget or better model template.

### Model selection

| Resource tier | Suggested Ollama model | Intended context |
| --- | --- | ---: |
| Low resource | `qwen3:1.7b` | 2,048 |
| Standard laptop | `qwen3:4b` | 4,096 |
| Higher-memory laptop | `qwen3:8b` | 4,096 |
| High performance | `qwen3:14b` | 8,192 |

These are the existing recommendation tiers, not guaranteed fit or latency estimates. Actual requirements depend on quantization, available RAM/VRAM, context length and system overhead. CPU-only inference is possible. The detector uses RAM, CPU information and NVIDIA GPU information where available; coverage of other GPU types is limited.

For embeddings, Meridian uses `sentence-transformers/all-MiniLM-L6-v2`, prepared explicitly while online. Runtime loading uses local files only. If the embedding cache is missing, the app must not invent vectors or silently call an external embedding service.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, CSS, bundled SVG assets |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic |
| Persistence | SQLite (`sqlite3`), additive migrations |
| Local text inference | Ollama, local Qwen-family model |
| Local embeddings | Sentence Transformers, all-MiniLM-L6-v2, PyTorch |
| Optional public research | BeautifulSoup and Python networking |
| Testing | pytest, Vitest, Testing Library, jsdom |
| Development / setup | Git, npm, PowerShell |

## Quick start

### 1. Prerequisites

- Python 3.11 (3.12 may also work; verify the resolved packages).
- Node.js 22.12+ and npm.
- [Ollama](https://ollama.com/) or the official [portable Windows archive](https://github.com/ollama/ollama/releases).
- Adequate local storage and memory for the selected model and embedding runtime.
- Internet during initial installation/model downloads; no external inference API key is needed.

### 2. Clone and install

From PowerShell:

```powershell
git clone -b arena/e9de38c7-t2 https://github.com/Sharon-Davasia/t2.git meridian
cd meridian
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\prepare_embeddings.py
cd frontend
npm.cmd ci
cd ..
```

The branch is specified because the reviewed implementation was published there. After the final implementation is transferred to the submission fork and merged, use that repository's final branch or release instead. `npm.cmd` avoids PowerShell's script execution-policy issue. The setup commands install dependencies and download the embedding cache; these are online preparation steps, not inference calls.

### 3. Prepare Ollama

Choose either standard Ollama installation or portable execution. With the Ollama server stopped, open a dedicated terminal and start it with cloud functionality disabled:

```powershell
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_HOST = "127.0.0.1:11434"
ollama serve
```

If an installed desktop instance is already running, exit that instance first so the intended server process inherits these settings. Verify the server log states `Ollama cloud disabled: true` and listens on `127.0.0.1:11434`.

In another terminal, choose and download a local model while online, only if not already installed:

```powershell
ollama pull qwen3:4b
ollama list
```

<details>
<summary><strong>Alternative: portable Ollama and an existing GGUF (no duplicate model download)</strong></summary>

Extract the complete official Windows ZIP into a dedicated temporary directory, for example `D:\Meridian-Ollama-Temp`. Start the portable server in its own PowerShell terminal:

```powershell
cd D:\Meridian-Ollama-Temp
$env:OLLAMA_MODELS = "$PWD\models"
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_HOST = "127.0.0.1:11434"
.\ollama.exe serve
```

From a separate terminal in the same directory, use the actual path to a compatible local GGUF file. The example path below is a placeholder for the operator's own model, not a file included in the repository.

```powershell
@"
FROM D:/path/to/Qwen3.5-4B-Q4_K_M.gguf
PARAMETER num_ctx 4096
PARAMETER temperature 0.2
"@ | Set-Content -Encoding ascii Modelfile
.\ollama.exe create qwen3.5:4b-local -f Modelfile
.\ollama.exe list
```

Ollama may copy the weights into the isolated temporary model store. This does not require another model download. Imported GGUF templates and exact model licenses must be inspected; support for one schema does not guarantee support for every workflow. Do not delete the original GGUF when cleaning up.

</details>

### 4. Start the application

Backend terminal, from the repository root:

```powershell
$env:DEFAULT_MODEL = "qwen3:4b"  # or your installed local model, e.g. qwen3.5:4b-local
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend terminal, from the repository root:

```powershell
cd frontend
npm.cmd run dev
```

| Service | URL |
| --- | --- |
| Meridian dashboard | http://127.0.0.1:5173 (or the printed Vite URL) |
| FastAPI documentation | http://127.0.0.1:8000/docs |
| Ollama | http://127.0.0.1:11434 |

Use the same `DEFAULT_MODEL` in any terminal running independent verification scripts. Shell environment variables do not automatically propagate to other already-open terminals. Keep the backend, frontend and Ollama on loopback; do not expose this unauthenticated prototype publicly.

For Linux/macOS use `python3.11 -m venv .venv`, `.venv/bin/python`, `npm` and `export DEFAULT_MODEL=qwen3:4b HF_HUB_OFFLINE=1` in place of the Windows commands. Platform support should be verified against the actual machine.

### Configuration

| Variable | Purpose |
| --- | --- |
| `DEFAULT_MODEL` | Installed local Ollama model tag; if unset, the app uses hardware-based recommendation. |
| `DB_PATH` | Optional SQLite path, default `./data/harvey.db`. |
| `HF_HUB_OFFLINE` | Set to `1` after embedding preparation. |
| `OLLAMA_NO_CLOUD` | Set to `1` for the **Ollama server process**, not merely the app. |
| `OLLAMA_HOST` | Set loopback binding for the server. The app itself uses a fixed endpoint. |
| `OLLAMA_MODELS` | Optional isolated model directory for portable use. |

See [.env.example](.env.example) and [Windows scripts](scripts/windows/). Set runtime variables in the shell; do not assume a configuration file is loaded automatically.

## Using Meridian

For a reproducible demonstration, use the explicitly synthetic [prospect CSV](data/samples/prospects.csv), [source text](data/samples/prospect.txt) and [sample replies](data/samples/replies.json). Synthetic inputs are not real prospect intelligence.

1. Create a product such as **Warehouse Planner**, inventory management software for retail businesses, under Products.
2. Select the product and generate its profile. Verify successful task completion under Activity before requesting its ICP.
3. Import the sample CSV under Prospects; select the prospect and save the supplied text as local evidence.
4. Open Intelligence and run the connected pipeline. Inspect the source quotes, hypotheses, scores and errors.
5. Open Outreach and review/edit the generated draft; do not send it automatically.
6. Classify a supplied sample reply under Replies and inspect the result.
7. Inspect real inference records under Activity, including the model, endpoint, latency and status.
8. Repeat with a materially different product, e.g. Recruiting Partner, and compare the ICP and prioritization. Do not claim the products rank differently unless actual scores demonstrate it.

A queued task is not a completed workflow. If the local model is slow or returns invalid JSON, inspect the queue and inference logs before creating duplicate requests. Preserve existing data and retry only the necessary task.

## Offline acceptance

The assignment requires all eight AI workflows to operate after internet disconnection. Download dependencies and both model types first. Disable cloud functionality on the Ollama server, disconnect external connectivity while retaining loopback, and record the actual network state and outbound traffic independently.

From the repository root, in a separate PowerShell terminal:

```powershell
$env:DEFAULT_MODEL = "qwen3.5:4b-local"  # replace with the installed tag if different
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe scripts\offline_acceptance.py --output ".\acceptance-$(Get-Date -Format yyyyMMdd-HHmmss)"
```

The script uses a fresh isolated SQLite database, synthetic prospects under two products, real local calls, local embeddings, ranking checks, several reply classifications and an API-to-queue pipeline exercise. It writes `report.json` with individual workflow results and inference logs. It does not populate the normal dashboard database. A result named `model_workflows_passed_network_verification_pending` still requires independent network evidence; the script alone cannot prove the connection was disabled or the server made no external requests.

Also demonstrate failure handling separately: stop Ollama, queue an AI task, perform an available deterministic operation, restart Ollama and verify queue recovery. Use the [network verification procedure](docs/NETWORK_VERIFICATION.md) and [demo guide](docs/DEMO_SCRIPT.md). Record the actual result, including failures.

## Verification and evidence

### Development regression results

The last coding-agent gate reported the following **before the local structured-generation correction**:

| Check | Reported result |
| --- | --- |
| Python backend tests | 91 passed (model calls mocked) |
| Frontend jsdom tests | 7 passed |
| TypeScript and Vite build | Passed |
| npm audit | Zero known vulnerabilities in that tested dependency set |
| Python pip check | Passed in the full declared sandbox environment |
| Python vulnerability audit | Three unresolved SoupSieve advisory entries; local editable project skipped |
| Browser verification in agent environment | Not run |

The `lint` script is TypeScript checking, not an independent linter. The counts are historical results, not a claim that the new local revision passes. See [dependency audit](docs/DEPENDENCY_AUDIT.md) and [historical evidence](test_evidence/README.md).

### Windows live observations — 3 December 2026

| Check | Observed outcome |
| --- | --- |
| Portable Ollama | 0.40.19; listening on `127.0.0.1:11434` |
| Cloud setting | Server reported `Ollama cloud disabled: true` |
| Local model | Imported Qwen3.5-4B-Q4_K_M GGUF as `qwen3.5:4b-local`; no new model download |
| Hardware | RTX 4050 Laptop GPU, 6 GiB VRAM; 5 GiB available at server startup |
| Local CLI text generation | Successful response |
| Direct structured profile diagnostic | Schema validation passed, 261 generated tokens, no separate thinking content, stop reason `stop` |
| Application dashboard | Started; displayed Ollama available |
| Product and data import | Product created; synthetic prospect CSV imported; source text saved |
| Initial integrated business-profile requests | Invalid JSON; nearly exhausted 4,096-token context |
| Full pipeline after local correction | Not yet confirmed |
| Complete disconnected acceptance and traffic capture | Pending |
| Stop/restart queue recovery on target machine | Pending |

The direct profile diagnostic is genuine local inference evidence, but it does not establish full application success, source accuracy, two-product ranking quality or offline acceptance. The initial application and successful direct call used different prompts/options; their token counts are not a controlled benchmark.

### Run checks locally

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\verify_no_cloud.py
.\.venv\Scripts\python.exe scripts\audit_runtime.py
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe scripts\smoke_embeddings.py
cd frontend
npm.cmd test
npm.cmd run typecheck
npm.cmd run build
npm.cmd audit
cd ..
```

Static checks and mocked tests are useful regression evidence, not a substitute for real inference and externally verified network isolation. The inherited `test_evidence/real_run/smoke_ollama.txt` is historical evidence, not a result of this implementation.

## Security, cost and limitations

Meridian has no paid inference API, token-billing integration or cloud model fallback in the application runtime design. Local computing still consumes hardware, electricity, storage and time. Initial software and model downloads require internet. Public collection requires network access when explicitly invoked. Independent capture is needed to verify the actual server and runtime network behavior.

| Area | Important boundary |
| --- | --- |
| Inference | Loopback-only client; cloud-name rejection is not a complete attestation of server behavior or model manifests. |
| Evidence | Quote matching does not independently establish the truth of a claim or guarantee model entailment. |
| Public collection | Bounded HTML collector only; no Scrapy or Playwright; no independent security review. |
| Persistence | Context checks improve reliability, but crash recovery can duplicate results and some historical records may be stale. |
| Outreach | Draft-only; basic email-address-based suppression is not comprehensive contact identity enforcement. |
| Deployment | Trusted single-user local environment; no authentication or production tenant isolation. |
| Licensing | Application AGPL-3.0-only; check exact model origin, revision and license, including the imported GGUF. |
| Dependencies | Python ranges are not a complete lockfile; reported advisories and exact installed transitive licenses require review. |

See [cost and dependencies](docs/COST_AND_DEPENDENCIES.md), [known limitations](docs/KNOWN_LIMITATIONS.md) and [security guidance](SECURITY.md). No complete production security assessment is claimed.

## Repository structure

```text
meridian/
├── app/
│   ├── main.py                 # FastAPI routes and lifecycle
│   ├── db.py                   # SQLite persistence
│   ├── migrations.py           # Schema evolution
│   ├── llm_client.py           # Local inference and logging
│   ├── hardware.py             # Hardware detection and model recommendations
│   ├── embeddings.py           # Local semantic embeddings
│   ├── scoring.py              # Deterministic qualification
│   ├── batch.py                # Import and scoring handlers
│   ├── prospects.py            # Prospect data and local page storage
│   ├── pipeline.py             # Connected workflow orchestration
│   ├── queue_worker.py         # Persistent task processing
│   ├── workflows/engine.py     # Structured sales intelligence workflows
│   └── research/public.py      # Optional bounded HTML collection
├── frontend/                  # React workspace, assets and UI tests
├── data/samples/               # Clearly labelled synthetic demonstration data
├── scripts/                    # Setup, smoke tests, audits and offline acceptance
├── tests/                      # Python regression suite
├── test_evidence/              # Historical verification and evidence index
├── docs/                       # Technical, provenance, cost and demo documents
├── .env.example
├── pyproject.toml
├── requirements.txt
├── LICENSE
├── NOTICE
└── README.md
```

## Assignment deliverables

| Required deliverable | Location / current status |
| --- | --- |
| Working application | [Setup](#quick-start); Windows startup demonstrated, full disconnected execution pending. |
| Forked GitHub repository | Source is accessible; actual upstream fork relationship pending. [Provenance](docs/PROVENANCE.md). |
| 5–10 minute recording | [Demo script](docs/DEMO_SCRIPT.md); recording pending. |
| Technical documentation | [Technical overview](docs/TECHNICAL_OVERVIEW.md). |
| Cost and dependency statement | [Cost and dependencies](docs/COST_AND_DEPENDENCIES.md), [dependency audit](docs/DEPENDENCY_AUDIT.md); exact transitive/model-revision inventory incomplete. |
| Test evidence | [Evidence index](test_evidence/README.md), [verification observations](#verification-and-evidence), [acceptance script](scripts/offline_acceptance.py). Genuine complete offline evidence pending. |
| Known limitations | [Known limitations](docs/KNOWN_LIMITATIONS.md). |

The authoritative requirements are EDXSO Assignment 2's supplied PDF. No hosted URL, completed recording, successful disconnected acceptance or official fork relationship is asserted here. Review the final revision and ensure the demonstrated and submitted versions match.

## License and attribution

Meridian is an extension of Harvey/Sellbird by Ethan Rogers and contributors. The inherited AGPL-3.0-only application license and applicable earlier MIT notices are preserved in [LICENSE](LICENSE) and [NOTICE](NOTICE). [Provenance](docs/PROVENANCE.md) documents the imported baseline and extension. Third-party software and model weights have their own licenses; the exact downloaded artifacts must be checked before redistribution.

I used AI-assisted development and documentation, and performed the documented local Windows checks. No coding-agent service is required at runtime. Model weights, private data, temporary verification databases and credentials are not intended to be committed to this repository.

---

<div align="center">
  <strong>Meridian</strong><br />
  From prospect evidence to meaningful outreach.<br />
  Local by architecture. Human-reviewed by design.
</div>
