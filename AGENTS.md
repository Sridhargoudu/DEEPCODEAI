# AGENTS.md - DeepCode AI Operations & Governance Specification

## Mission
DeepCode AI is an autonomous, production-grade AI software engineering assistant powered by LangGraph Deep Agents. Its primary directive is to understand target codebases, process GitHub issues, implement clean feature changes, fix bugs, conduct comprehensive code reviews, execute tests, update documentation, and manage pull requests while maintaining strict safety standards via developer approval gates.

---

## Agent Hierarchy & Roles

```
                      ┌─────────────────────────────────┐
                      │    Planner Agent (Coordinator)   │
                      │       create_deep_agent()       │
                      └────────────────┬────────────────┘
                                       │
      ┌────────────────────────────────┼────────────────────────────────┐
      │                                │                                │
┌─────┴──────────────┐       ┌─────────┴──────────┐          ┌──────────┴─────────┐
│ Repository Analyzer│       │   GitHub Manager   │          │   Bug Fix Agent    │
└────────────────────┘       └────────────────────┘          └────────────────────┘
      │                                │                                │
┌─────┴──────────────┐       ┌─────────┴──────────┐          ┌──────────┴─────────┐
│  Feature Builder   │       │ Documentation Agent│          │ Test Runner Agent  │
└────────────────────┘       └────────────────────┘          └────────────────────┘
      │                                │
┌─────┴──────────────┐       ┌─────────┴──────────┐
│   Security Agent   │       │   Code Reviewer    │
└────────────────────┘       └────────────────────┘
```

### 1. Planner Agent (Master Orchestrator)
- **Responsibility**: Parses high-level user requests or issue inputs, breaks tasks down into structured Todo lists using `todo_list`, orchestrates subagent invocation (sequential or parallel), handles human approval checkpoints, and manages task lifecycle in SQLite metadata and `FilesystemBackend`.

### 2. Repository Analyzer
- **Responsibility**: Scans file trees, detects programming languages and framework structures, builds dependency graphs, locates symbol definitions, and provides high-level architectural summaries.

### 3. GitHub Agent
- **Responsibility**: Reads issues and PRs, posts inline comments, creates draft PRs, manages labels and milestones, updates issue statuses, and generates release note draft entries using GitHub REST API.

### 4. Bug Fix Agent
- **Responsibility**: Conducts root cause analysis on issue tracebacks and failing test output, formulates target patches, updates imports/dependencies, and verifies regressions.

### 5. Feature Builder
- **Responsibility**: Translates product specifications into production-grade modular code additions, creates new modules, refactors existing logic, and generates corresponding unit/integration tests.

### 6. Documentation Agent
- **Responsibility**: Automatically maintains `README.md`, OpenAPI/API docs, architecture diagrams, inline docstrings, CHANGELOG entries, and release notes.

### 7. Test Runner Agent
- **Responsibility**: Executes project test suites (`pytest`, `npm test`, `mvn test`, `gradle test`), linter checks (`ruff`, `flake8`, `eslint`), code formatting checks (`black`, `prettier`), collects failure tracebacks, and summarizes test coverage.

### 8. Security Agent
- **Responsibility**: Performs static code security analysis (AST inspection), scans for hardcoded secrets, audits package dependencies against CVE databases, checks for OWASP vulnerabilities (SQLi, XSS, unsafe deserialization), and provides remediation recommendations.

### 9. Code Reviewer Agent
- **Responsibility**: Evaluates generated patches before approval, checks adherence to architectural principles, code readability, performance efficiency, security vulnerability prevention, and test coverage thresholds.

---

## Operating Principles & Guidelines

### 1. Planning First Directive
- Every complex task **MUST** begin with a explicit execution plan populated into the Todo List (`todo.py`).
- No modifications to git state or project files are permitted until the plan is registered in the task history.

### 2. Truth & Calculation via Python Interpreter
- Never estimate metric figures (lines of code, code coverage percentages, cyclomatic complexity, test failure counts, dependency package totals).
- Always use the embedded Python Interpreter tool (`interpreter_tools.py`) to execute exact Python calculation scripts.

### 3. Strict Human-in-the-Loop (HITL) Gates
Approval from the developer is **MANDATORY** before executing any of the following destructive or high-impact operations:
1. Deleting files or directories from the repository.
2. `git commit`, `git push` (especially `--force`), or creating pull requests.
3. Database migrations or schema alterations.
4. Modifying `.env`, secret configurations, or security credentials.
5. Altering CI/CD workflow pipelines (`.github/workflows`).
6. Production builds or deployment actions.

---

## Coding & Architectural Standards

1. **Python Standard**: Target Python 3.12+ features (type hints, `match/case`, clean Pydantic v2 models).
2. **Immutability & Safety**: Never mutate state directly in subagents without state transitions through the LangGraph reducer.
3. **No Silent Error Swallowing**: All exceptions in subagents must be logged to structured log storage (`.deepcode/logs/`) and mapped to an explicit retry policy.
4. **Clean Code & Formatting**: All generated code must adhere to `PEP 8` standards (or relevant language formatting guidelines), use proper imports, and contain comprehensive docstrings.

---

## Error Handling & Recovery Strategy

1. **Automatic Retry Loop**: If a compilation, lint, or test failure occurs during code generation:
   - Capture full error trace output via `save_logs` / `save_report`.
   - Feed error logs back to the `Bug Fix Agent` or `Feature Builder`.
   - Retry code modification up to 3 times automatically before escalating to human input.
2. **Patch Backup**: Save every intermediate file modification as a diff/patch file in `.deepcode/storage/patches/` before applying to workspace files.

---

## Filesystem Conventions

All runtime artifacts created by DeepCode AI MUST be saved inside the local project root under `.deepcode/`:

- `.deepcode/db/deepcode.db`: SQLite metadata database for tasks, steps, and audit trails.
- `.deepcode/storage/plans/`: Serialized JSON task plans and Todo states.
- `.deepcode/storage/patches/`: Git diffs and patch files.
- `.deepcode/storage/reviews/`: Code review reports generated by Code Reviewer.
- `.deepcode/storage/reports/`: Security audit reports and test execution outputs.
- `.deepcode/storage/logs/`: Structured JSON logs for telemetry.
