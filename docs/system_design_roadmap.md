# DeepCode Studio: System Design & Dashboard Enhancement Blueprint

This document outlines high-level architectural improvements, system design enhancements, and UI/UX dashboard features to elevate **DeepCode Studio** to an enterprise-grade AI Native IDE.

---

## 1. System Architecture & Infrastructure Enhancements

```mermaid
graph TD
    A[Client IDE Web App] -->|WebSocket / gRPC| B[FastAPI Gateway]
    B -->|Event Stream| C[Kafka / Redis Event Bus]
    C --> D[Planner Orchestrator]
    D --> E[Subagent Worker Pool]
    
    subgraph "Ephemeral Sandbox Execution"
        E --> F[Kubernetes / gVisor Pod]
        E --> G[Docker Container Sandbox]
    end

    subgraph "Semantic Memory & AST Cache"
        D --> H[PGVector / ChromaDB Memory]
        D --> I[Tree-Sitter Symbol Graph]
    end
```

### 1.1 Distributed Multi-Tenant Sandbox Pools (gVisor / K8s CRD)
- **Problem**: Host-based execution poses security risks when AI agents run arbitrary user code or untrusted dependencies.
- **Solution**:
  - Deploy **Kubernetes Ephemeral Pods** using `gVisor` (runsc) runtime sandbox containers.
  - Implement Pod templates with CPU/Memory cgroups, read-only root filesystems, and strict egress firewall rules (allowing only approved API endpoints).

### 1.2 Event-Driven Pub/Sub Subagent Architecture (Redis Streams / NATS)
- **Problem**: Synchronous sequential step loops slow down agent workflows.
- **Solution**:
  - Replace direct blocking calls with an asynchronous **Event Bus**.
  - Subagents emit typed events (`AgentStarted`, `ToolCalled`, `PatchGenerated`, `TestExecuted`, `ApprovalRequired`).
  - Enables true parallel sweeps where `RepoAnalyzer`, `SecurityAgent`, and `TestRunner` execute concurrently and stream updates to the IDE frontend in real time.

### 1.3 Semantic Vector Memory Store (PGVector / ChromaDB)
- **Problem**: Agents lose context between user sessions and re-analyze the repository from scratch.
- **Solution**:
  - Store project architecture summaries, coding guidelines, previous bug fixes, and API usage patterns in a local vector database.
  - Subagents query vector memory via RAG (Retrieval-Augmented Generation) before modifying code.

### 1.4 Incremental Tree-Sitter AST & Symbol Graph Indexing
- **Problem**: Text-based search lacks semantic symbol awareness (functions, classes, callers).
- **Solution**:
  - Integrate `tree-sitter` parsers for Python, TypeScript, Java, and C++.
  - Build an in-memory symbol dependency graph for instantaneous definition lookup, call tree inspection, and breaking change detection.

---

## 2. Agent Dashboard & UI/UX Design Enhancements

### 2.1 Live Agent Telemetry Grid (Dark Glassmorphism Aesthetic)
- **Real-Time Token Bandwidth Gauge**: Display live breakdown of Input Tokens vs. Output Tokens per active subagent.
- **Live Cost & Budget Tracker**: Track cumulative cost ($) with configurable spending thresholds and auto-pause gates.
- **Latency & Tool Call Heatmap**: Visual timeline illustrating subagent response latency and tool execution durations (`pytest`, `ast_search`, `git_diff`).

### 2.2 Interactive React Flow DAG Graph (`@xyflow/react`)
- **Glowing Animated Nodes**: Custom node visualizer showing agent states:
  - 🔵 **Blue Pulse**: Executing
  - 🟡 **Yellow Amber**: Waiting for HITL Approval
  - 🟢 **Green Solid**: Completed Successfully
  - 🔴 **Red Ring**: Failed / Automatic Retry Loop Active
- **Subagent Node Inspector**: Clicking any node opens a slide-over panel displaying exact prompt context, tool inputs, stdout/stderr, and model response tokens.

### 2.3 Partial Diff Acceptance & 3-Way Merge Viewer
- **Line-by-Line Partial Accept**: Allow developers to accept specific lines or chunks of AI-generated code edits while rejecting others.
- **3-Way Conflict Resolution**: Interactive merge view for resolving conflicts when AI patches overlap with manual user edits.

### 2.4 Human-in-the-Loop (HITL) Safety Gate Control Drawer
- **Unified Pending Queue**: Side drawer displaying all pending agent approval requests (`git commit`, `git push`, file deletion, DB migrations).
- **One-Click "Approve with Modification"**: Enables developers to edit proposed shell commands or commit messages directly inside the approval modal before execution.

---

## 3. Recommended Implementation Roadmap

| Phase | Feature | Tech Stack | Impact |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Dynamic User API Keys & Settings UI | React, FastAPI, Pydantic | Enables multi-user key privacy |
| **Phase 2** | Live Token & Cost Telemetry Dashboard | Recharts, Zustand, Socket.IO | Complete visibility into agent resource consumption |
| **Phase 3** | Interactive Subagent Node Inspector in React Flow | `@xyflow/react`, TailwindCSS | Full transparency into agent reasoning and tool calls |
| **Phase 4** | Tree-Sitter Incremental AST Graph | Python Tree-Sitter, FastAPI | Instant symbol lookup & cross-file reference tracking |
| **Phase 5** | Distributed gVisor Container Sandbox Pool | Docker, Kubernetes, gVisor | Enterprise-grade security & isolation |
