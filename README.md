# DeepCode AI 🤖⚡

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python" alt="Python 3.12+"/>
  <img src="https://img.shields.io/badge/LangGraph-Deep%20Agents-orange" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/Next.js-15-black?logo=next.js" alt="Next.js"/>
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT License"/>
  <img src="https://img.shields.io/badge/Status-Production%20Ready-brightgreen" alt="Status"/>
</p>

**Production-Grade Autonomous AI Coding Assistant Built with LangGraph Deep Agents**

DeepCode AI is an enterprise-ready autonomous AI software engineering assistant — similar in concept to GitHub Copilot Workspace, Devin, or OpenHands. Powered by **LangGraph Deep Agents** and an **OmniRoute ModelRouter**, it scans software repositories, analyzes GitHub issues, implements code modifications, reviews pull requests, runs multi-ecosystem test suites, audits security vulnerabilities, updates documentation, and manages git workflows with mandatory **Human-in-the-Loop (HITL)** approval gates.

---

## 🚀 Key Features & Capabilities

- **Deep Agents Architecture**: Built using `create_deep_agent()`, master `PlannerOrchestrator`, specialized subagents, and `FilesystemBackend` persistence.
- **OmniRoute ModelRouter**: Intelligent multi-provider LLM routing across OpenAI, Anthropic, Google, DeepSeek, Groq, and Ollama with strategies: `fixed`, `failover`, `cost_optimized`, `latency_optimized`, `quality_optimized`, `round_robin`.
- **8 Specialized Subagents**:
  1. 🔍 **Repository Analyzer**: File tree indexing, language/framework detection, symbol search, dependency graph mapping.
  2. 🐙 **GitHub Manager**: Reads issues/PRs, creates draft PRs, comments, tags, updates issue status.
  3. 🐛 **Bug Fix Agent**: Traceback root cause analysis, targeted patch formulation, regression prevention.
  4. 🛠️ **Feature Builder**: New module creation, interface updates, business logic implementation, test generation.
  5. 📝 **Documentation Agent**: Auto-generates `README.md`, API references, `CHANGELOG.md` updates, release notes.
  6. 🧪 **Test Runner Agent**: `pytest`, `npm test`, `mvn test`, `gradle test`, linters, formatters, test coverage calculation.
  7. 🛡️ **Security Agent**: Hardcoded secret scanning, static AST analysis, vulnerability dependency auditing (OWASP Top 10).
  8. 🕵️ **Code Reviewer**: 5-pillar code review engine evaluating git diffs before approval.
- **Parallel Subagent Execution Engine**: Concurrently executes repository analysis and security scanning to accelerate pipeline throughput.
- **Strict Developer Approval Gates**: Destructive operations (git commit, push, PR creation, file deletion, DB migrations, secret edits) require human approval.
- **Exact Calculation via Python Interpreter**: Never estimates metrics — executes exact Python code to calculate lines of code, code coverage percentages, and complexity metrics.
- **Web-Based IDE**: Full browser IDE powered by Next.js 15 + Monaco Editor with live agent dashboard, workflow graph, terminal, and git panel.
- **SQLite Metadata & Filesystem Persistence**: Maintains task history, audit trails, intermediate diff patches, reviews, and logs in `.deepcode/`.

---

## 🛠️ Quickstart

### 1. Installation via `uv`

```bash
# Clone the repository
git clone https://github.com/Sridhargoudu/DEEPCODEAI.git
cd DEEPCODEAI

# Install package dependencies using uv
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e .[dev]
```

### 2. Configuration

Copy the sample configuration file and populate your LLM API keys:

```bash
cp .env.example .env
```

Edit `.env` with your preferred provider:

```env
# Choose your LLM provider
MODEL_PROVIDER=openai          # openai | anthropic | google | deepseek | groq | ollama
LLM_MODEL=gpt-4o
ROUTING_STRATEGY=failover      # fixed | failover | cost_optimized | latency_optimized | quality_optimized | round_robin

# API Keys (only the ones you use)
OPENAI_API_KEY=sk-proj-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza-...

# GitHub Integration
GITHUB_TOKEN=ghp_...
GITHUB_REPOSITORY=owner/repo
```

### 3. Usage

#### CLI Execution
```bash
# Analyze target codebase
deepcode analyze --path .

# Run autonomous task
deepcode run "Fix authentication token expiration handling in auth module"

# Start local development server
deepcode serve --host 127.0.0.1 --port 8000
```

#### Web IDE (Frontend)
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

#### Docker Compose (Full Stack)
```bash
docker-compose up --build
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
```

---

## 🔀 OmniRoute ModelRouter

DeepCode AI includes a built-in multi-provider LLM router (`deepcode/router/`) that intelligently routes requests across providers:

| Strategy | Description |
|---|---|
| `fixed` | Always use the configured primary model |
| `failover` | Retry with next provider on failure |
| `cost_optimized` | Choose cheapest model meeting quality threshold |
| `latency_optimized` | Choose fastest responding model |
| `quality_optimized` | Choose highest-quality model |
| `round_robin` | Distribute load evenly across providers |

**Supported Providers**: OpenAI, Anthropic, Google (Gemini), DeepSeek, Groq, Ollama (22 models total)

Per-agent model overrides are configurable via `RouterSettings.agent_overrides`. Router metrics are broadcast live via WebSocket (`router:metric` events) to the frontend agent dashboard.

**API Endpoints:**
- `GET /api/router/settings` — Current routing configuration
- `GET /api/router/metrics` — Live performance metrics per provider
- `GET /api/router/models` — All available models catalogue

---

## 📐 High-Level Architecture

```mermaid
graph TD
    User([Developer]) --> CLI[DeepCode CLI / REST API]
    CLI --> Planner[Planner Orchestrator / create_deep_agent]

    Planner --> Todo[Todo List Tracker]
    Planner --> DB[(SQLite Metadata)]
    Planner --> FS[FilesystemBackend Storage]

    Planner --> Router[OmniRoute ModelRouter]
    Router --> OpenAI[OpenAI GPT-4o]
    Router --> Anthropic[Anthropic Claude]
    Router --> Google[Google Gemini]
    Router --> Groq[Groq / DeepSeek]
    Router --> Ollama[Ollama Local]

    Planner --> Parallel[Parallel Execution Engine]
    Parallel --> RA[Repository Analyzer]
    Parallel --> SA[Security Scanner Agent]

    Planner --> Sequential[Specialized Subagent Execution]
    Sequential --> BF[Bug Fix Agent]
    Sequential --> FB[Feature Builder]
    Sequential --> TR[Test Runner Agent]
    Sequential --> CR[Code Reviewer Subagent]
    Sequential --> DA[Documentation Agent]
    Sequential --> GA[GitHub Manager Agent]

    CR --> HITL{Human Approval Gate}
    HITL -->|Approved| Commit[Git Commit / Draft PR Creation]
    HITL -->|Rejected| Retry[Revise Plan & Patch]
```

---

## 📁 Project Structure

```
deepcode-ai/
├── deepcode/               # Core Python package
│   ├── agents/             # 8 specialized subagents
│   ├── graph/              # LangGraph state & builder
│   ├── router/             # OmniRoute ModelRouter
│   ├── tools/              # Filesystem, git, GitHub, security tools
│   ├── human_in_the_loop/  # HITL approval gates
│   ├── sandbox/            # Isolated execution sandbox
│   ├── mcp/                # MCP client integration
│   ├── storage/            # FilesystemBackend persistence
│   ├── task_management/    # Todo list tracker
│   ├── db/                 # SQLite models & database
│   ├── api.py              # FastAPI REST + WebSocket server
│   ├── cli.py              # Typer CLI entrypoint
│   └── config.py           # Pydantic settings
├── frontend/               # Next.js 15 Web IDE
│   └── src/components/IDE/ # Monaco Editor, Agent Dashboard, etc.
├── docs/                   # Architecture & developer guides
├── tests/                  # pytest test suite
├── skills/                 # Agent skill definitions (Markdown)
├── AGENTS.md               # Agent hierarchy & governance spec
├── docker-compose.yml      # Full-stack Docker deployment
└── pyproject.toml          # Python package configuration
```

---

## 📚 Documentation

Detailed guides are available in the [`docs/`](./docs/) directory:

| Guide | Description |
|---|---|
| [Architecture](./docs/architecture.md) | System design, agent hierarchy, data flow |
| [Setup Guide](./docs/setup_guide.md) | Installation, dependencies, environment setup |
| [Developer Guide](./docs/developer_guide.md) | Extending agents, adding tools, API reference |
| [Deployment Guide](./docs/deployment_guide.md) | Docker, cloud, production hardening |
| [Troubleshooting](./docs/troubleshooting_guide.md) | Common issues and debugging tips |
| [Contributing](./docs/contributing_guide.md) | PR workflow, code style, testing requirements |

---

## 🧪 Running Tests

```bash
# Run full test suite with coverage
pytest --cov=deepcode --cov-report=term-missing

# Run specific test module
pytest tests/test_model_router.py -v

# Run with parallel workers
pytest -n auto
```

Test files cover: API endpoints, CLI, config, planner, subagents, model router, storage, tools, e2e workflows, and HITL approval flows.

---

## 🔒 Security

- All destructive operations require explicit human approval (HITL gates)
- Secrets are never logged or stored in plaintext
- Security Agent performs OWASP Top 10 checks on generated code
- `.env` is excluded from git via `.gitignore`
- Dependencies audited against CVE databases

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgements

Built on top of: [LangGraph](https://github.com/langchain-ai/langgraph), [LangChain](https://github.com/langchain-ai/langchain), [FastAPI](https://fastapi.tiangolo.com/), [Next.js](https://nextjs.org/), [Monaco Editor](https://microsoft.github.io/monaco-editor/), [React Flow](https://reactflow.dev/)
