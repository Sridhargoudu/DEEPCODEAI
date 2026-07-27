# Skill: Dependency Updates Playbook

## Purpose
Audit, update, and test third-party dependencies while preserving compatibility and security.

## Workflow
1. **Manifest Inspection**:
   - Parse package specifications (`pyproject.toml`, `package.json`, `pom.xml`).
2. **Vulnerability Audit**:
   - Execute `scan_dependencies()` to flag deprecated or compromised dependencies.
3. **Upgrade & Verification**:
   - Update target version strings in project manifest files using `update_file()`.
   - Re-run test suite (`run_pytest()`, `run_npm()`).
   - If tests fail, rollback changes using `git_restore()` and report incompatibility details.
