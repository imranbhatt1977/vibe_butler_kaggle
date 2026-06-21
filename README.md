# Vibe Butler

Vibe Butler is a secure personal concierge agent designed to help professionals manage their workday. It enables users to check calendar schedules, research topics using a local knowledge base, and generate daily digests sent via email. 

Safety and isolation are primary design principles of Vibe Butler, incorporating sub-agent tool isolation, Human-in-the-Loop (HITL) approval for emails, prompt injection filtering, and explanations for permission requests.

---

## 🏗️ Multi-Agent Architecture

Vibe Butler uses a hierarchical multi-agent pattern built using the **Gemini Enterprise Agent Development Kit (ADK)**:

```
                  ┌───────────────┐
                  │  VibeButler   │ (Root Coordinator Agent)
                  └───────┬───────┘
         ┌────────────────┼────────────────┐
         ▼                ▼                ▼
┌────────────────┐┌───────────────┐┌───────────────┐
│ CalendarAgent  ││ ResearchAgent ││DigestEmailAgent│
└────────────────┘└───────────────┘└───────────────┘
```

- **`VibeButler` (Root Agent):** Coordinates user requests, delegates tasks to specialists, compiles summaries, and enforces overall security boundary checks.
- **`CalendarAgent`:** Exposes calendar event fetching (`get_calendar_events`). Restricted from researching or emailing.
- **`ResearchAgent`:** Exposes local knowledge base file search (`search_knowledge_base`). Restricted from accessing calendar or emailing.
- **`DigestEmailAgent`:** Exposes email dispatches (`send_digest_email`). Restricted from calendar and research. Wraps the email dispatch tool with Human-in-the-Loop confirmation.

---

## 📁 Project Structure

```
vibe-butler/
├── app/                           # Core Agent Codebase
│   ├── app_utils/                 # Helper utilities (telemetry, typing)
│   ├── agent.py                   # Main Agent & sub-agents definitions
│   └── fast_api_app.py            # FastAPI Application exposing ADK endpoints
│
├── data/                          # Personal Knowledge Base Documents
│   ├── ai_security_papers.md      # MIT & security abstract docs
│   └── concierge_policies.md      # HITL & explanation policies
│
├── tests/                         # Testing Harness
│   ├── eval/                      # Evaluation Suite (Datasets & Configs)
│   ├── integration/               # E2E & Server integration tests
│   └── unit/                      # Business logic & safety unit tests
│
├── Dockerfile                     # Service containerization recipe
├── pyproject.toml                 # Dependencies and build configuration
└── README.md                      # Project documentation (this file)
```

---

## 🚀 Getting Started

### 📋 Prerequisites
- **uv**: Fast Python packaging manager ([Install](https://docs.astral.sh/uv/getting-started/installation/))
- **Google Cloud SDK**: For accessing Google GenAI services ([Install](https://cloud.google.com/sdk/docs/install))
- **agents-cli**: Google Agents CLI tool:
  ```bash
  uv tool install google-agents-cli
  ```

### ⚙️ Installation
Installs all dependencies (including dev and evaluation packages) in a virtual environment:
```bash
agents-cli install
```

---

## 💻 Running & Querying the Agent

Because starting the local server from scratch in the background takes slightly longer on Windows than the default 30-second timeout of the `agents-cli run` command, it is recommended to start the server in a separate terminal tab first:

### 1. Start the API Server
```bash
uv run uvicorn app.fast_api_app:app --port 8000
```

### 2. Query the Agent locally
Use the CLI run command targeting the active server:
```bash
# General Query
uv run agents-cli run --url http://127.0.0.1:8000 --mode adk --app-name app "What is your purpose?"

# Calendar Query
uv run agents-cli run --url http://127.0.0.1:8000 --mode adk --app-name app "What's on my calendar for 2026-06-20?"

# Knowledge Base Research Query
uv run agents-cli run --url http://127.0.0.1:8000 --mode adk --app-name app "Research AI security papers"

# Sensitive Action (Daily Digest)
uv run agents-cli run --url http://127.0.0.1:8000 --mode adk --app-name app "Send a daily digest email to client@example.com"
```

### 3. Interactive Testing (Playground)
Launch the local development UI (playground) to test chat and confirm/reject sensitive tool calls interactively:
```bash
uv run agents-cli playground
```

---

## 🧪 Tests & Evaluations

### 1. Pytest Test Suite
To run all unit, integration, E2E, and safety tests:
```bash
uv run pytest -v
```

### 2. Run Evaluations
Generate trace logs and grade them using programmatic and LLM-as-a-judge metrics:
```bash
# Generate traces from tests/eval/datasets/basic-dataset.json
uv run agents-cli eval generate

# Grade traces using metrics defined in tests/eval/eval_config.yaml
uv run agents-cli eval grade
```
*Grades and HTML summaries are saved directly to `artifacts/grade_results/`.*
