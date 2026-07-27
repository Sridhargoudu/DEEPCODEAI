# Skill: Testing Playbook

## Purpose
Automate test execution, linter checks, formatter enforcement, and failure analysis across multiple ecosystems (Python, Node, Java).

## Workflow
1. **Framework Discovery**:
   - Detect test runners (`pytest`, `npm test`, `mvn test`, `gradle test`).
2. **Execution**:
   - Execute test suites using dedicated tools (`run_pytest()`, `run_npm()`, etc.).
   - Execute linter checks via `run_lint()` and code formatting via `run_formatter()`.
3. **Failure Analysis**:
   - Parse stdout/stderr output into structured error records.
   - Run Python Interpreter to compute precise test coverage metrics and pass percentages.
4. **Log Persistence**:
   - Save full raw execution log to `.deepcode/storage/logs/test_run.log`.
