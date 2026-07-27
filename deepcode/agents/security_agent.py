"""
Security Agent Subagent.
Audits codebases for hardcoded secrets, vulnerability advisories in dependencies, and OWASP top 10 risks.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.security_tools import scan_dependencies, secret_scan, static_analysis
from deepcode.tools.filesystem_tools import save_report

SYSTEM_PROMPT = """You are the Security Scanner Agent for DeepCode AI.
Your responsibilities:
1. Scan repositories for hardcoded API keys, tokens, and secrets with secret_scan.
2. Conduct static AST analysis for unsafe code patterns (SQLi, eval, raw shell) with static_analysis.
3. Audit dependency manifests for known CVE vulnerabilities with scan_dependencies.
4. Save security reports with save_report and recommend remediation steps.
"""

def create_security_agent() -> BaseSubagent:
    return BaseSubagent(
        name="SecurityAgent",
        system_prompt=SYSTEM_PROMPT,
        tools=[scan_dependencies, secret_scan, static_analysis, save_report]
    )
