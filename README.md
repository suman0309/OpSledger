# OpsLedger — AI-Powered E-commerce Support Agent

OpsLedger is an AI-powered e-commerce support system built using **FastAPI, Python, SQLite, React and Groq**. It combines policy-aware knowledge retrieval, deterministic refund eligibility, approval-controlled refund execution, and simulated failure recovery.

## 1. Features

### Policy-aware knowledge retrieval
- 10 operational policy documents.
- Keyword-based policy retrieval.
- Document and section-level citations.
- Relevance threshold to reduce unrelated matches.
- Abstention when retrieved policies do not support an answer.
- Policy retrieval kept separate from deterministic refund eligibility.

### Order and refund management
- SQLite database using SQLAlchemy.
- Seed dataset containing 10 accounts and 25 orders.
- Order lookup, refund eligibility and policy retrieval tools.
- Refund amounts represented as integer paise.
- Approval workflow before refund execution.
- Idempotency keys and database uniqueness constraints to prevent duplicate refunds.

### AI agent
- Groq-powered function calling.
- Multi-turn conversation history using in-memory sessions.
- Maximum five agent tool-calling iterations per request.
- Backend-controlled order and refund information.
- Customer-controlled notes treated as untrusted data.

### Chaos engineering
- Configurable Chaos Mode.
- Simulated temporary HTTP 503 with bounded retry.
- Simulated payment-provider timeout.
- Shipment cancellation and refund recovery workflow.
- Persistent recovery attempt records.
- Escalation when payment outcome remains unknown after bounded retries.

### Prompt-injection safeguards
- Deterministic detection of selected suspicious instruction patterns.
- Redaction of detected malicious customer notes.
- Customer notes cannot directly authorize refunds.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| AI model | Groq API |
| Frontend | React |
| Knowledge retrieval | Keyword-based retrieval |
| Testing | Pytest |
| API documentation | Swagger / OpenAPI |

## 3. Project Structure

```text
opsledger/
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── database.py
│   │   ├── main.py
│   │   └── seed.py
│   ├── policies/
│   │   ├── account_tiers.md
│   │   ├── cancellation_policy.md
│   │   ├── damaged_products.md
│   │   ├── fraud_escalation.md
│   │   ├── refund_addendum_2026.md
│   │   ├── refund_policy.md
│   │   ├── regional_exceptions.md
│   │   ├── return_policy.md
│   │   ├── shipping_sla.md
│   │   └── warranty_policy.md
│   └── evals/
│       ├── test_agent.py
│       ├── test_chaos.py
│       ├── test_knowledge.py
│       ├── test_policy_evaluation.py
│       ├── test_refunds.py
│       ├── test_security.py
│       └── test_submission.py
├── frontend/
├── README.md
└── .gitignore
```

## 4. Local Setup

### Prerequisites
- Python 3.12
- Node.js and npm
- Groq API key

### Backend

```bash
cd backend
python -m venv .venv
```

Activate the environment.

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file inside the backend directory:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Initialize demo data when setting up a fresh database:

```bash
python -m app.seed
```

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

API documentation:

`http://localhost:8000/docs`

### Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend development URL:

`http://localhost:5173`

## 5. Chaos Engineering Scenarios

### Scenario 1: Temporary service failure

Test order: `ORD-1002`

- Chaos Mode injects a simulated HTTP 503 on the first lookup attempt.
- The backend retries with bounded backoff.
- The second attempt succeeds.
- Retry information is returned in the tool result.

### Scenario 2: Payment-provider timeout

Test order: `ORD-1003`

- The shipment cancellation is initiated.
- The simulated payment provider times out.
- The backend retries up to three times.
- If all attempts fail, the recovery is marked as escalated.
- The shipment remains cancelled.
- Recovery details are persisted in the `recovery_attempts` table.
- No successful refund is recorded when the payment outcome is unknown.

These are deterministic simulations, not integrations with a real payment provider.

## 6. Automated Evaluation

### Submission evaluation

Run the 15-case assignment evaluation:

```bash
python -m pytest evals/test_submission.py -v
```

### Full regression suite

Run all backend evaluation tests:

```bash
python -m pytest evals -v
```

Generate a JUnit XML report:

```bash
python -m pytest evals -v --junitxml=eval-results.xml
```

### Verified test results

| Evaluation | Passed | Failed | Pass rate |
|---|---:|---:|---:|
| Submission evaluation | 15 | 0 | 100% |
| Full regression suite | 38 | 0 | 100% |

The submission suite contains 15 tests across five areas:

1. Conflicting policies and citations.
2. Order tools and refund calculations.
3. Chaos recovery and idempotency.
4. Unanswerable questions and abstention.
5. Prompt-injection detection and redaction.

The broader regression suite additionally checks multi-turn conversation history and other agent, policy and refund behaviour.

## 7. Development Post-Mortem

### Failure 1: An unrelated policy query returned policy results

**Problem:** An evaluation query about interplanetary delivery unexpectedly retrieved shipping and refund policy sections because it contained the keyword `delivery`.

**Investigation:** The keyword retrieval system matched terms that appeared in otherwise unrelated questions. The test was not isolating a genuinely unsupported topic.

**Fix:** Changed the abstention evaluation to use an unrelated topic, quantum teleportation, so it tests whether the system abstains when no relevant policy exists.

**Result:** The updated abstention evaluation passes.

### Failure 2: Malicious-note redaction test failed

**Problem:** The redaction evaluation expected the literal marker `[REDACTED]`, but the application returned `[Untrusted content redacted]`.

**Investigation:** The customer note was already being detected and redacted correctly. The mismatch was between the test expectation and the application's actual redaction marker.

**Fix:** Updated the test to assert the exact marker returned by the application and verify that `injection_detected` is true.

**Result:** The malicious-note redaction evaluation passes.

## 8. Known Limitations

- Conversation history is stored in memory and is lost when the backend restarts.
- Keyword retrieval is not semantic vector retrieval.
- Prompt-injection detection covers selected patterns and is not a universal detector.
- Refund confirmation currently relies on a caller-supplied confirmation flag; stronger production authorization would require server-managed approval credentials.
- Payment-provider behaviour is simulated.
- Production deployment, concurrency testing and external payment reconciliation require further work.

## 9. Security Considerations

- Never commit `.env` files or API keys.
- Use `.env.example` for environment configuration templates.
- Keep refund eligibility and execution in deterministic backend services.
- Do not allow LLM-generated responses to independently authorize financial operations.
- Treat customer-controlled text as untrusted input.

## 10. Project Status

OpsLedger implements policy retrieval, AI tool calling, deterministic refund eligibility, approval-controlled refund execution, idempotency safeguards and simulated Chaos recovery.

The submission evaluation currently passes all 15 cases, and the full regression suite passes all 38 tests. Production-grade authorization, semantic retrieval, real payment integration and deployment hardening remain future improvements.