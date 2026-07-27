# Skill: Documentation Playbook

## Purpose
Maintain accurate, comprehensive project documentation synchronization across all codebase changes.

## Workflow
1. **Scope Assessment**:
   - Determine modified features or API endpoints.
2. **Execute Updates**:
   - Update `README.md` with new configuration parameters or usage examples via `generate_readme()`.
   - Update API specifications via `generate_api_docs()`.
   - Record user-facing changes in `CHANGELOG.md` via `update_changelog()`.
3. **Validation**:
   - Verify all code snippets in markdown files are syntactically valid.
