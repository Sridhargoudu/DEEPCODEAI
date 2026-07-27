# Skill: Bug Fix Playbook

## Purpose
Guide the AI Coding Assistant in identifying, isolating, patching, and verifying software bugs safely without introducing regressions.

## Workflow
1. **Gather Telemetry & Reproduce**:
   - Read issue details via `read_issue()` or error logs.
   - Run tests using `run_pytest()` / `run_npm()` to establish a failing baseline.
2. **Root Cause Analysis**:
   - Locate offending source files using `search_files()` and `search_symbol()`.
   - Inspect stack traces and trace back variable states.
3. **Formulate Fix**:
   - Create a minimal patch modifying existing code using `update_file()`.
   - Ensure imports and dependencies are updated as necessary.
4. **Verification**:
   - Re-run test suite. Confirm original test passes and no new test failures occur.
5. **Code Review & Report**:
   - Request `Code Reviewer` subagent to review fix diff.
   - Save patch artifact using `save_patch()`.

## Decision Rules
- If fix alters a public interface, verify all call sites.
- If bug root cause is ambiguous, write a reproduction unit test first.

## Escalation Rules
- Escalate to Human Approval if fix requires schema changes or breaking API adjustments.
