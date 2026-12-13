# DeepCode AI

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python" alt="Python 3.12+"/>
  <img src="https://img.shields.io/badge/LangGraph-Deep%20Agents-orange" alt="LangGraph"/>
  <img src="https://img.shields.io/badge/Next.js-14-black?logo=next.js" alt="Next.js 14"/>
  <img src="https://img.shields.io/badge/FastAPI-WebSocket%20%2B%20SSE-009688" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT License"/>
</p>

**Open-Source, BYOK (Bring Your Own Key) Autonomous AI Coding Assistant & Web IDE powered by LangGraph, FastAPI, and Next.js 14.**

DeepCode AI connects to **your own LLM API key** — **Google Gemini** (default: `gemini-3.8-flash`), Anthropic Claude, OpenAI, DeepSeek, Groq, or local Ollama — with zero dependency on external routing proxies. It includes 8 specialized engineering subagents, 9 executable Markdown skill playbooks, real-time WebSocket workflow tracking, token-by-token SSE chat streaming, `@file` context mentions, persistent MCP server management, Monaco Editor + side-by-side DiffEditor, and Human-in-the-Loop (HITL) approval gates.

---

## Key Features

- **BYOK Multi-Provider Model Layer (`deepcode/router/`)**:
  - Defaults to **Google Gemini** (`gemini-3.8-flash`, supports `GOOGLE_API_KEY` and `GEMINI_API_KEY`).
  - Also supports Anthropic Claude, OpenAI, DeepSeek, Groq, and local Ollama.
  - Persistent, secret-safe settings saved in `.deepcode/config/settings.json` (`GET /api/settings` returns only `*_api_key_set` booleans, never raw keys).
  - Fail-fast handling on quota/auth errors (`429 RESOURCE_EXHAUSTED`, `403`, `404`).
  - Strategies: `fixed` (direct, default), `failover`, `cost_optimized`, `latency_optimized`, `quality_optimized`, `round_robin`, plus per-agent model overrides.
- **8 Specialized Subagents (`deepcode/agents/`)**:
  1. **RepoAnalyzer** — file tree indexing, language/framework detection, symbol search.
  2. **SecurityAgent** — secret scanning, static AST analysis, dependency CVE auditing.
  3. **BugFixer** — root cause analysis, targeted patches, test verification.
  4. **FeatureBuilder** — modular feature implementation and unit tests.
  5. **TestRunner** — `pytest`, `npm test`, `mvn`, `gradle`, linters, formatters.
  6. **CodeReviewer** — 5-pillar diff review with PASS/REJECT verdict.
  7. **DocWriter** — README, API docs, and `CHANGELOG.md` updates.
  8. **GitHubAgent** — issues, pull requests, comments, labels, and release notes.
- **9 Executable Skill Playbooks (`skills/*.md` + `deepcode/skills/`)**:
  - Loaded dynamically via `GET /api/skills` and runnable in one click from the **Skills** sidebar panel or slash commands: `/analyze`, `/fix`, `/feature`, `/security`, `/test`, `/review`, `/docs`, `/deps`, `/release`.
- **Fast Conversational Chat & Autonomous Agent Modes**:
  - **`Auto` | `Chat` | `Agent`** toggle in the right panel.
  - **Chat mode**: single direct call with **token-by-token SSE streaming** (`POST /api/agents/chat/stream`).
  - **Agent mode**: full multi-agent orchestration with bounded ReAct tool loops, live workflow graph updates, expandable tool output chips, and automatic Explorer refresh (`workspace:file_changed`).
  - **`@file` context mentions**: reference workspace files directly in prompts (e.g., `@README.md` or `@deepcode/api.py`).
  - **Task History drawer**: inspect and replay past SQLite task executions (`GET /api/agents/tasks`).
- **Real MCP Server Registry (`deepcode/mcp/client.py`)**:
  - Persistent `.deepcode/config/mcp_servers.json` supporting JSON-RPC 2.0 `tools/list` and `tools/call` over **HTTP/SSE** and **stdio** transports.
  - Manage servers directly inside the **Extensions** panel (`GET/POST /api/mcp/servers`, `DELETE /api/mcp/servers/{id}`).
- **Local Machine Project Browsing in Docker**:
  - `docker-compose.yml` mounts `${USERPROFILE:-${HOME}}:/host_home` so the IDE can browse and edit local projects on Windows/macOS/Linux directly inside Docker.
  - Automatic Windows path translation (e.g., `C:\Users\...\Downloads\my-app` -> `/host_home/Downloads/my-app`).
- **Strict Human-in-the-Loop (HITL) Gates**:
  - Destructive operations (`delete_file`, `git_commit`, `git_push`, `create_pr`, migrations, secret edits) trigger live WebSocket approval modals (`POST /api/agents/approval`).
- **Web IDE (`frontend/`)**:
  - Next.js 14 + Monaco Editor + side-by-side `DiffEditor` (Accept/Reject), global search & replace (`GET /api/workspace/search`), Git panel, interactive terminal, live React Flow workflow graph, Skills panel, Extensions/MCP panel, and clean BYOK Settings panel.

---

## Quickstart (Docker — Recommended)

### 1. Clone & Configure Environment
```bash
git clone https://github.com/Sridhargoudu/DEEPCODEAI.git
cd DEEPCODEAI
cp .env.example .env
```

Edit `.env` and add your API key (Google Gemini is the default):
```env
MODEL_PROVIDER=google
LLM_MODEL=gemini-3.8-flash
ROUTING_STRATEGY=fixed
GOOGLE_API_KEY=your_gemini_api_key_here
```

### 2. Start with Docker Compose
```bash
docker compose up --build -d
```

- **Web IDE:** http://localhost:3000
- **Backend API & Swagger Docs:** http://localhost:8000/docs
- **WebSocket Stream:** `ws://localhost:8000/ws/ide`

You can also enter or update your API key directly in the UI under **Settings -> Provider -> API Key -> Save Settings** (persisted across container restarts in the `deepcode-data` volume).

To stop:
```bash
docker compose down
```

---

## Local Development (Without Docker)

### Backend
```bash
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -e ".[dev]"
uvicorn deepcode.api:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

### CLI
```bash
deepcode analyze --path .
deepcode run "Fix authentication token expiration handling"
deepcode serve --host 127.0.0.1 --port 8000
```

---

## Key API Endpoints

| Method & Endpoint | Description |
|---|---|
| `GET /api/workspace/info` | Active workspace path, task count, telemetry |
| `GET /api/workspace/dirs` | Browse local/host subdirectories |
| `GET /api/workspace/recent` | Detected local projects |
| `POST /api/workspace/open` | Open local workspace (supports Windows path translation) |
| `GET /api/workspace/search?query=...` | Search across workspace files |
| `GET /api/workspace/git/file-diff?path=...` | HEAD vs working-tree content for `DiffEditor` |
| `GET /api/skills` / `GET /api/skills/{id}` | List and inspect `skills/*.md` playbooks |
| `POST /api/agents/chat/stream` | Fast SSE token-streaming chat (supports `@file`) |
| `POST /api/agents/chat` | Single-call conversational chat |
| `POST /api/agents/task` | Launch autonomous multi-agent workflow (supports `skill_id` & `@file`) |
| `GET /api/agents/tasks` | Past SQLite task history |
| `GET /api/agents/approvals/pending` / `POST /api/agents/approval` | HITL approval workflow |
| `GET / POST /api/settings` | Secret-safe persistent BYOK settings |
| `GET / POST / DELETE /api/mcp/servers` | Manage persistent MCP servers |
| `POST /api/mcp/servers/{id}/tools` / `execute` | Live JSON-RPC 2.0 MCP tool discovery and execution |

---

## Project Structure

```
deepcode-ai/
├── deepcode/
│   ├── agents/             # 8 specialized subagents + multi-turn ReAct BaseSubagent
│   ├── graph/              # PlannerOrchestrator, parallel sweep, LangGraph builder
│   ├── router/             # BYOK ModelRouter (Gemini, Claude, OpenAI, DeepSeek, Groq, Ollama)
│   ├── skills/             # Dynamic loader for skills/*.md playbooks
│   ├── mcp/                # Persistent JSON-RPC 2.0 MCP client (HTTP/SSE & stdio)
│   ├── human_in_the_loop/  # Thread-safe async HITL ApprovalManager
│   ├── tools/              # Repo, git, GitHub, security, testing, docs, interpreter tools
│   ├── db/                 # SQLite persistence (tasks, steps, approval audits)
│   ├── storage/            # FilesystemBackend artifacts (.deepcode/storage/)
│   ├── sandbox/            # Docker & local shell execution engine
│   ├── api.py              # FastAPI REST + WebSocket + SSE server
│   ├── cli.py              # Typer CLI entrypoint
│   └── config.py           # Pydantic settings
├── frontend/               # Next.js 14 Web IDE (Monaco, React Flow, Tailwind, Zustand)
├── skills/                 # 9 Markdown engineering playbooks
├── docs/                   # Architecture, setup, deployment, developer guides
├── tests/                  # pytest test suite
├── docker-compose.yml      # Full-stack Docker setup with /host_home mount
├── Dockerfile.backend      # Python 3.12 backend container
└── pyproject.toml          # Package config & dependencies
```

---

## Testing

```bash
pytest -q
```

---

## Security

- `.env` and `.deepcode/` (including saved API keys and SQLite DB) are excluded via `.gitignore`.
- `GET /api/settings` never returns raw API key values.
- Destructive operations require explicit HITL approval.

---

## License

MIT License. See [LICENSE](LICENSE).
