# Skill: Code Review Playbook

## Purpose
Enforce code quality, maintainability, performance, security, and architectural alignment on all proposed git changes.

## Workflow
1. **Fetch Diff**:
   - Collect git changes using `git_diff()`.
2. **Analysis Categories**:
   - **Bugs & Edge Cases**: Check for unhandled exceptions, null pointer access, index out of bounds.
   - **Security**: Look for unvalidated inputs, raw SQL strings, hardcoded keys.
   - **Performance**: Detect unnecessary loops, redundant DB queries, memory leaks.
   - **Clean Architecture**: Check naming conventions, modularity, comment clarity.
3. **Generate Review Report**:
   - Construct markdown review summary with line-by-line comments.
   - Save via `save_review()`.
4. **Approval Gate Decision**:
   - Pass review if no critical/high issues are found; reject with actionable suggestions if issues persist.
