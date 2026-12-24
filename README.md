# FinAgent — Multi-Agent AI Platform for Intelligent Payment Dispute Resolution

FinAgent helps a support analyst reconstruct a disputed payment. It links a customer's words to a stored payment, checks for other settlements, compares receipt fields, retrieves a policy, and proposes the next action. All funds, accounts and payment events are simulated.

![Customer portal](screenshots/customer.png)

## Start locally

Use 64-bit Python 3.12 on Linux or Windows, Tesseract OCR with English on PATH, and Node 22 for rebuilding the frontend. Allow several GB for PyTorch and dependencies. From this folder run `./start.sh` on Linux or `start.cmd` in Windows Command Prompt. Open http://localhost:5173 and see the API at http://localhost:8002/docs. A single FastAPI process serves the compiled React application and API on both ports, so cookies stay on the same origin. Stop with Ctrl+C. After initial setup, activate .venv and run `python run_local.py` for a quick restart.

### Clone and run on Windows

Use PowerShell with Python 3.12, Node.js 22 and Git installed. Install Tesseract with English and add it to PATH for screenshot and scanned PDF support.

```powershell
git clone https://github.com/pavansairouthu979/FinAgent.git
cd FinAgent
.\start.cmd
```

For Linux, replace the last line with `./start.sh`. On first start the scripts install dependencies, compile the interface, restore the two trained classifier checkpoints and policy indexes, and seed a local database. Allow internet access for the public MiniLM and SmolLM2 weights (about 350 MB combined) and dependencies. No API key or model training is required. Wait for the server to finish startup before opening http://localhost:5173. The separate offline project archive already includes the weights and built interface.

Export settings in .env.example in your shell if needed. USE_LLM=0 disables reply ranking. DEMO_PASSWORD sets the password at first seed. Changing it also requires manual sign-in instead of the built-in shortcuts. Only load trusted local joblib and FAISS files.

Use `docker compose up --build` for PostgreSQL instead of local SQLite. Compose uses named volumes and downloads its own models. Stop the native server first. For frontend development run the API with `python -m uvicorn desk:app --port 8002`, then `cd frontend && npm ci --legacy-peer-deps && npm run dev`. Rebuild static files with `npm run build` after changes.

## Demo walkthrough

Click any role on the login page. The local password for all three is **Harbor!2026Demo**.

| Account | What to try |
|---|---|
| customer@demo.test | Open Transactions, choose TX-01-002 and describe the duplicate. Return to Cases to continue the conversation. |
| analyst@demo.test | Review cases, select the duplicate, assign it, inspect the two settlement IDs and policy, then approve the simulated refund. Download the case report. |
| admin@demo.test | Inspect Activity, Evaluation and Policies. The administrator also has analyst access. |

The first accepted duplicate refund changes the example balance from ₹50,000 to ₹52,000. A second approval for that transaction is blocked, including through another ticket. To repeat the demo use a fresh SQLite filename via DATABASE_URL and run setup_demo.py before launch. Newly registered users receive their own simulated payments.

| Payment suffix | Example complaint | Evidence or next step |
|---|---|---|
| 002 | I was charged twice for one order | Two distinct settlements. Only the second is eligible for human review. |
| 003 | My payment failed but I was debited | Trace an unreversed debit |
| 004 | My refund has not arrived | Check pending refund without promising a date |
| 005 | Someone used my card without permission | Escalate to security review |
| 006 | My order never arrived | Ask for delivery evidence |
| 007 | The receipt amount is wrong | Attach data/mismatch.pdf generated during seeding. Compare ₹99 to ₹440. |
| 001 | Something looks strange | Ask for clarification and involve an analyst |

Use fictional data only. PNG, JPEG and PDF files up to 4 MiB are accepted. PDF support is limited to three pages. For best OCR results put Transaction ID, Merchant, Date (YYYY-MM-DD), Amount and Status on separate labeled lines. The server keeps comparison outcomes and discards the original upload. OCR cannot authenticate a document.

## Architecture

```mermaid
flowchart LR
 UI[React + TypeScript] --> API[FastAPI sessions and roles]
 API --> SQL[(SQLAlchemy SQLite or PostgreSQL)]
 API --> OCR[PyMuPDF and Tesseract]
 API --> Graph[LangGraph investigation]
 Graph --> ML[MiniLM and logistic regression]
 Graph --> Tools[Validated LangChain tools]
 Tools --> SQL
 Tools --> FAISS[Provider-specific FAISS indexes]
 Graph --> LLM[Local SmolLM2 reply ranking]
 Analyst[Authenticated analyst] --> Review[Human review endpoint]
 Review --> SQL
```

```mermaid
erDiagram
 USERS ||--o{ SESSIONS : authenticates
 USERS ||--o{ PAYMENTS : owns
 USERS ||--o{ TICKETS : submits
 USERS o|--o{ TICKETS : assigned
 PAYMENTS ||--o{ TICKETS : disputed
 TICKETS o|--o{ EVENTS : records
 USERS ||--o{ EVENTS : acts
```

```mermaid
flowchart TD
 Classify --> Investigate --> Retrieve
 Retrieve -->|refund or debit| Refund --> Risk
 Retrieve -->|other| Risk
 Risk --> Recommend
 Recommend -->|review required| Handoff --> Ticket
 Recommend -->|other| Ticket
```

The seven roles share typed graph state. The classifier predicts a raw Banking77 label. Explicit rules handle payment language, ambiguous inputs, conflicting transaction references and security triggers. Account scope comes from the session. Retrieval accepts a matching simulation section above a cosine threshold of 0.26. Payments and refund eligibility use database checks. SmolLM2 ranks approved sentences in four workflows. A fixed template supplies the transaction facts. The graph marks handoffs and the API persists the ticket, events and evidence. Only a staff request can credit the simulated balance. The graph has no refund execution tool.

## Source map

- frontend/ contains React, Vite, Tailwind, an adapted shadcn/ui button, Lucide and Recharts.
- desk.py, store.py, seed_database.py and receipt.py implement protected endpoints, persistence, fixtures and verification.
- banking.py, build_vector_store.py, investigation.py and fraud_bridge.py handle training, retrieval, routing and optional local risk scoring.
- benchmark.py, notebooks/, docs/ and screenshots/ contain reproducible checks and results.
- app.py, engine.py, complaints.py and the original CFPB scripts remain available. See [legacy instructions](README-legacy.md). Run the older standalone app separately on a trusted machine only.

## Reproduce and test

Install requirements-dev.txt for notebooks and tests, then run `python -m playwright install chromium`. With initialized assets run `python -m pytest -q`. For a disposable browser test on Linux use the commands below in the active virtual environment. The browser test approves a simulated refund and should use a fresh database each time.

```sh
export DATABASE_URL=sqlite:///browser-$(date +%s).db
python setup_demo.py
python run_local.py
# In another terminal with the virtual environment active
python browser_desk.py
```

See [data sources](docs/DATA.md), [evaluation](docs/EVALUATION.md) and [delivery checks](CHECKLIST.md).

## Boundaries

Local educational prototype. Public demo credentials, a single-process rate limiter, serialized inference, basic masking, and automatic demo seeding make it unsuitable for production. Do not enter personal or financial information. Before deployment, remove demo access, isolate OCR, enforce edge request limits, configure TLS and managed identity, add database migrations and retention controls, and test concurrent reviews. Audit events are application records, not tamper-proof logs. No bank connection or payment processor is configured.

## Train alternative intent models on Kaggle

Download [notebook 06](notebooks/06_Kaggle_FinAgent.ipynb), import it into Kaggle, enable Internet and a T4 GPU, and run all cells. The notebook downloads and verifies the same Banking77 split. It includes the training code. Kaggle supplies CUDA PyTorch, so avoid installing the local CPU requirements in that notebook.

Start with `MODELS = ['deberta-base']`. To compare several models, choose `['deberta-base', 'roberta', 'MiniLM']` before training. Additional choices include distilbert, deberta-large, setfit and TF-IDF. The larger DeBERTa option needs more memory. The SetFit implementation trains contrastive pairs and then a linear head. Only completed evaluations appear in the dashboard.

Download FinAgent-models.zip from the notebook Output. Extract its data/experiments folder into the local data/experiments directory. Back up existing experiments first. Use the matching baseline artifacts if your ensemble includes them. Only load your own trusted checkpoints. Start the server from PowerShell with the name of a completed experiment.

```powershell
$env:INTENT_MODEL = "deberta-base"
.\start.cmd
```

Set INTENT_MODEL to MiniLM to return to the default. Use ensemble to try the included calibrated MiniLM + TF-IDF vote without GPU training. A local data/experiments/ensemble/vote.json takes precedence over the included vote. The raw intent can still be overridden by the documented safety and routing rules. Changing the classifier does not rescore historical tickets.

In a compatible GPU environment, use `python train_intents.py roberta --epochs 4 --batch 8` to train one model. Use `python intent_models.py MiniLM TF-IDF` to refit the calibrated vote. Scores, class order and confusion matrices go to data/experiments. After replacing a member, refit the ensemble before using it.
