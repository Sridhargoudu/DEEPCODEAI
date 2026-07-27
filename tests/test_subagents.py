"""
Unit tests for specialized subagent definitions and invocation.
"""

from deepcode.agents.repo_analyzer import create_repo_analyzer
from deepcode.agents.github_agent import create_github_agent
from deepcode.agents.bug_fixer import create_bug_fixer
from deepcode.agents.feature_builder import create_feature_builder
from deepcode.agents.doc_writer import create_doc_writer
from deepcode.agents.test_runner import create_test_runner
from deepcode.agents.security_agent import create_security_agent
from deepcode.agents.code_reviewer import create_code_reviewer

def test_subagent_creation():
    repo_agent = create_repo_analyzer()
    assert repo_agent.name == "RepoAnalyzer"
    assert len(repo_agent.tools) > 0

    github_agent = create_github_agent()
    assert github_agent.name == "GitHubAgent"

    bug_agent = create_bug_fixer()
    assert bug_agent.name == "BugFixer"

    feature_agent = create_feature_builder()
    assert feature_agent.name == "FeatureBuilder"

    doc_agent = create_doc_writer()
    assert doc_agent.name == "DocWriter"

    test_agent = create_test_runner()
    assert test_agent.name == "TestRunner"

    sec_agent = create_security_agent()
    assert sec_agent.name == "SecurityAgent"

    reviewer_agent = create_code_reviewer()
    assert reviewer_agent.name == "CodeReviewer"

def test_subagent_execution_fallback():
    repo_agent = create_repo_analyzer()
    res = repo_agent.run("Analyze current folder files.")
    assert "agent_name" in res
    assert res["agent_name"] == "RepoAnalyzer"
