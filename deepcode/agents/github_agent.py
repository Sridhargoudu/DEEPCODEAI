"""
GitHub Agent Subagent.
Handles issues, pull requests, comments, labels, status updates, and release notes via GitHub API.
"""

from deepcode.agents.base import BaseSubagent
from deepcode.tools.github_tools import (
    read_issue, create_pr, read_pr, comment_issue,
    list_repositories, update_issue_status, assign_labels
)

SYSTEM_PROMPT = """You are the GitHub Manager Subagent for DeepCode AI.
Your responsibilities:
1. Fetch and read GitHub issue details and discussion threads.
2. Read and analyze pull request diffs and reviews.
3. Draft pull requests with detailed titles, descriptions, and branch specs.
4. Update issue statuses, assign labels, and post inline comments.
5. Generate release note entries.
"""

def create_github_agent() -> BaseSubagent:
    return BaseSubagent(
        name="GitHubAgent",
        system_prompt=SYSTEM_PROMPT,
        tools=[read_issue, create_pr, read_pr, comment_issue, list_repositories, update_issue_status, assign_labels]
    )
