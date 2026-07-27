# Skill: Feature Development Playbook

## Purpose
Guide the implementation of new capabilities, business logic, endpoints, or components in a target project while upholding architectural patterns.

## Workflow
1. **Requirement Analysis**:
   - Parse target issue/specification.
   - Map existing architecture via `Repository Analyzer`.
2. **Design & Plan**:
   - Outline modules to be created or modified.
   - Populate task items in `todo_list`.
3. **Incremental Implementation**:
   - Create new files using `write_file()`.
   - Update existing modules using `update_file()`.
   - Maintain formatting and type safety.
4. **Test Generation**:
   - Generate unit and integration tests covering positive and negative cases.
   - Verify coverage with Python Interpreter calculations.
5. **Review & Documentation**:
   - Trigger `Code Reviewer` and `Security Agent`.
   - Update API documentation and CHANGELOG via `Documentation Agent`.

## Best Practices
- Keep components modular and single-responsibility.
- Export unambiguous public symbols with complete type hints.
