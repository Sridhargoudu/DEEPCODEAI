# Skill: Security Review Playbook

## Purpose
Identify vulnerabilities, hardcoded secrets, unsafe dependency versions, and OWASP top 10 risks in codebases.

## Workflow
1. **Secret Scanning**:
   - Run `secret_scan()` across repository tracking patterns for API keys, private tokens, passwords, and AWS credentials.
2. **Static AST Analysis**:
   - Run `static_analysis()` to detect unsafe functions (`eval`, raw shell commands, unescaped SQL queries).
3. **Dependency Scanning**:
   - Run `scan_dependencies()` against vulnerability advisories.
4. **Remediation & Report**:
   - Save security audit report to `.deepcode/storage/reports/security_audit.json`.
   - Alert developer immediately if critical vulnerabilities are discovered.
