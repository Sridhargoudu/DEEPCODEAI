# Skill: Repository Analysis Playbook

## Purpose
Build a detailed structural, framework, and dependency map of a target codebase.

## Workflow
1. **Directory & Language Scan**:
   - Run `read_repository()` to traverse workspace file structure.
   - Detect configuration files (`pyproject.toml`, `package.json`, `pom.xml`, `build.gradle`, `Cargo.toml`).
2. **Framework & Package Manager Identification**:
   - Parse package manifests to identify core frameworks (FastAPI, React, Spring Boot, Next.js).
3. **Dependency Graph Construction**:
   - Extract direct and transitive dependencies.
   - Use Python Interpreter to compute total module counts and code statistics.
4. **Architecture Synthesis**:
   - Summarize entry points, configuration layers, data access objects, and API controllers.
   - Save report to `.deepcode/storage/reports/repo_analysis.json`.
