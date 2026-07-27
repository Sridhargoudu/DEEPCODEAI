# DeepCode Studio Architecture Specification

DeepCode Studio is an autonomous, production-grade AI Native Integrated Development Environment (IDE) powered by LangGraph Deep Agents. The system is designed following clean architecture principles, decoupling the high-performance Next.js web application, real-time WebSocket messaging layer, FastAPI agent service backend, Docker sandbox execution engine, and MCP tool connectors.

---

## 1. High-Level Architecture Diagram

```
+-----------------------------------------------------------------------------------+
|                                  USER / DEVELOPER                                 |
+-----------------------------------------------------------------------------------+
                                         │  (HTTP REST / WebSockets)
                                         ▼
+-----------------------------------------------------------------------------------+
|                          DEEPCODE STUDIO FRONTEND (Next.js 14)                    |
|  ┌───────────────────┐ ┌───────────────────┐ ┌───────────────────┐ ┌────────────┐  |
|  │  Monaco Editor    │ │ File Explorer     │ │ xterm.js Terminal │ │ Git Panel  │  |
|  └───────────────────┘ └───────────────────┘ └───────────────────┘ └────────────┘  |
|  ┌───────────────────┐ ┌───────────────────┐ ┌───────────────────┐ ┌────────────┐  |
|  │  AI Chat Panel    │ │ Agent Dashboard   │ │ React Flow Graph  │ │ Live Diffs │  |
|  └───────────────────┘ └───────────────────┘ └───────────────────┘ └────────────┘  |
|  ┌─────────────────────────────────────────────────────────────────────────────┐  |
|  │              Zustand Realtime State Engine & Socket.IO Client               │  |
|  └─────────────────────────────────────────────────────────────────────────────┘  |
+-----------------------------------------------------------------------------------+
                                         │  (WebSocket & REST API)
                                         ▼
+-----------------------------------------------------------------------------------+
|                           FASTAPI AGENT BACKEND SERVICE                           |
|  ┌─────────────────────────────────────────────────────────────────────────────┐  |
|  │                     FastAPI Server & Async Socket.IO Hub                    │  |
|  └───────────────────────────────┬─────────────────────────────────────────────┘  |
|                                  │
|  ┌───────────────────────────────┴─────────────────────────────────────────────┐  |
|  │                       Planner Agent (Coordinator)                           │  |
|  │            Dynamic Todo Generation & LangGraph State Reducer                │  |
|  └───────┬────────────┬─────────────┬─────────────┬─────────────┬──────────────┘  |
|          │            │             │             │             │
|          ▼            ▼             ▼             ▼             ▼
|    ┌──────────┐ ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
|    │ Repo     │ │ Bug Fix  │  │ Feature  │  │ Security │  │ Git      │
|    │ Analyzer │ │ Agent    │  │ Builder  │  │ Agent    │  │ Agent    │
|    └──────────┘ └──────────┘  └──────────┘  └──────────┘  └──────────┘
|          │            │             │             │             │
|          ▼            ▼             ▼             ▼             ▼
|    ┌──────────┐ ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
|    │ Testing  │ │ Doc      │  │ Code     │  │ Deploy   │  │ Dep      │
|    │ Agent    │ │ Writer   │  │ Reviewer │  │ Agent    │  │ Agent    │
|    └──────────┘ └──────────┘  └──────────┘  └──────────┘  └──────────┘
+-----------------------------------------------------------------------------------+
                                         │
                 ┌───────────────────────┼───────────────────────┐
                 ▼                       ▼                       ▼
+--------------------------------+ +--------------------+ +---------------------+
|      DOCKER SANDBOX ENGINE     | | MCP INTEGRATION    | | STORAGE & METADATA  |
|  - Isolated Code Execution     | | - GitHub API       | | - SQLite DB         |
|  - Subprocess PTY Terminal     | | - Postgres / Redis | | - Filesystem Backend|
|  - Test Runner / Linters       | | - Slack / Linear   | | - JSON Memory Store |
+--------------------------------+ +--------------------+ +---------------------+
```

---

## 2. Core Architectural Subsystems

### 2.1 Frontend Subsystem (Next.js / Monaco / xterm.js / React Flow)
- **Monaco Editor Component**: Complete VS Code editor engine supporting multi-tab editing, syntax highlighting across 40+ languages, definition lookup, find/replace, and live diff rendering.
- **xterm.js Terminal Component**: Multi-tab terminal interface connected over WebSocket binary stream directly into the Docker Sandbox PTY execution container.
- **Agent Workflow Visualizer**: Built with `@xyflow/react`, dynamically rendering the execution DAG of the active LangGraph agents, highlighting active node transitions, execution timing, token usage, and subagent state.
- **Human-in-the-Loop (HITL) Gate Modal**: Modal dialog triggered whenever an agent requests a restricted operation (`git commit`, `git push`, file deletion, dependency installation, database migration).

### 2.2 Backend Agent & API Subsystem (FastAPI / LangGraph)
- **FastAPI Application**: Asynchronous REST & WebSocket server providing endpoints for workspace CRUD, terminal stream, agent task launch, live state subscription, and security gates.
- **Planner Orchestrator**: LangGraph DAG engine that breaks down user requests into actionable Todo lists, dispatches subagents in sequence or parallel, handles checkpointing, and enforces HITL gates.
- **Specialized Subagents**:
  1. `RepoAnalyzer`: AST traversal, symbol indexing, architecture synthesis.
  2. `BugFixer`: Root cause traceback analysis, targeted patch synthesis.
  3. `FeatureBuilder`: Modular feature development, clean code generation.
  4. `TestingAgent`: Automated execution of test suites (`pytest`, `npm test`, `vitest`).
  5. `SecurityAgent`: Static security inspection, secret detection, OWASP check.
  6. `CodeReviewer`: Clean code evaluation, performance & safety review.
  7. `DocWriter`: Automatic documentation, release notes, changelog generation.
  8. `GitAgent`: Commit creation, branching, merging, pull request management.
  9. `DeploymentAgent`: Docker, Kubernetes, CI/CD workflow generation.

### 2.3 Execution & Sandbox Engine (Docker)
- **Docker Sandbox Manager**: Mounts workspace code volume into ephemeral Docker containers with strict resource caps, isolated network permissions, and security constraints.
- **Host Safety Directive**: AI agents execute shell tools, linters, builds, and test commands strictly inside the sandbox container. Host machine filesystem and processes remain completely isolated.

### 2.4 MCP (Model Context Protocol) Integration Layer
- **MCP Client Manager**: Client implementation supporting stdio and HTTP/SSE transports for external MCP tool providers: GitHub API, Slack, Jira, Linear, Notion, PostgreSQL, Kubernetes.

### 2.5 Storage & Memory Layer
- **SQLite Database**: `.deepcode/db/deepcode.db` storing tasks, step logs, approvals, metric counters, token usage, and execution timing.
- **Filesystem Backend**: `.deepcode/storage/` storing serialized plan JSONs, intermediate git patches, security reports, code review summaries, and repository memory items.

---

## 3. Communication Protocols

1. **REST API**: Sync operations (file retrieval, user auth, workspace query, settings configuration).
2. **WebSockets (Socket.IO)**: Bidirectional real-time stream:
   - `terminal:data` & `terminal:input` (Interactive shell stream).
   - `agent:event` (Live node transitions, tool calls, token counts).
   - `agent:todo` (Dynamic todo progress updates).
   - `agent:approval_request` & `agent:approval_response` (HITL gates).
   - `editor:diff` (Live preview of agent code edits).
