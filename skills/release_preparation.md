# Skill: Release Preparation Playbook

## Purpose
Orchestrate release readiness by packaging changes, preparing draft pull requests, updating release documentation, and requesting final approval.

## Workflow
1. **Sanity Audit**:
   - Confirm all tests pass (`run_pytest()`).
   - Confirm security scan returns zero critical findings (`secret_scan()`).
2. **Documentation Packaging**:
   - Generate versioned release notes entry in `CHANGELOG.md`.
3. **Branch & Commit**:
   - Confirm git status (`git_status()`).
   - Prompt user approval for `git_commit()`.
4. **Pull Request Drafting**:
   - Prompt user approval for `create_pr()`.
   - Submit draft PR with complete issue reference and breakdown of changes.
