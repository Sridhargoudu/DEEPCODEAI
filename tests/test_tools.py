"""
Unit tests for real tool implementations across all 8 tool suites.
"""

import os
from deepcode.tools.repo_tools import read_repository, search_files, read_file, write_file, update_file, search_symbol
from deepcode.tools.git_tools import git_status, git_diff, git_branch, git_commit, git_checkout, git_restore
from deepcode.tools.github_tools import (
    read_issue, create_pr, read_pr, comment_issue, list_repositories,
    update_issue_status, assign_labels
)
from deepcode.tools.testing_tools import run_pytest, run_maven, run_gradle, run_npm, run_lint, run_formatter
from deepcode.tools.doc_tools import generate_readme, update_changelog, generate_api_docs
from deepcode.tools.security_tools import scan_dependencies, secret_scan, static_analysis
from deepcode.tools.filesystem_tools import save_patch, save_report, save_review, save_logs
from deepcode.tools.interpreter_tools import python_interpreter

def test_repo_tools(sample_repo):
    scan_res = read_repository.invoke({"root_path": str(sample_repo)})
    assert "Repository Scan Summary" in scan_res
    assert "Python" in scan_res

    search_res = search_files.invoke({"pattern": "main", "root_path": str(sample_repo)})
    assert "main.py" in search_res

    read_res = read_file.invoke({"file_path": str(sample_repo / "main.py")})
    assert "def hello()" in read_res

    write_res = write_file.invoke({"file_path": str(sample_repo / "new_mod.py"), "content": "# New Module\n"})
    assert "Successfully created" in write_res

    update_res = update_file.invoke({
        "file_path": str(sample_repo / "main.py"),
        "target_content": "def hello():",
        "replacement_content": "def hello_world():"
    })
    assert "Successfully updated" in update_res

    sym_res = search_symbol.invoke({"symbol_name": "hello_world", "root_path": str(sample_repo)})
    assert "hello_world" in sym_res

def test_git_tools(sample_repo):
    status_out = git_status.invoke({"cwd": str(sample_repo)})
    assert isinstance(status_out, str)

    diff_out = git_diff.invoke({"staged": False, "cwd": str(sample_repo)})
    assert isinstance(diff_out, str)

    branch_out = git_branch.invoke({"cwd": str(sample_repo)})
    assert isinstance(branch_out, str)

def test_github_tools():
    issue_out = read_issue.invoke({"issue_number": 42})
    assert "42" in issue_out

    pr_out = create_pr.invoke({"title": "Fix login bug", "body": "PR description", "head_branch": "fix/login"})
    assert "PR" in pr_out or "Pull Request" in pr_out or "Draft" in pr_out

    read_pr_out = read_pr.invoke({"pr_number": 10})
    assert "PR #10" in read_pr_out

    comment_out = comment_issue.invoke({"issue_number": 42, "comment_body": "Looking into this."})
    assert "comment" in comment_out.lower()

    repos_out = list_repositories.invoke({})
    assert "Repository" in repos_out

    status_upd = update_issue_status.invoke({"issue_number": 42, "state": "closed"})
    assert "Updated Issue #42" in status_upd

    labels_out = assign_labels.invoke({"issue_number": 42, "labels": ["bug", "priority-high"]})
    assert "Assigned labels" in labels_out

def test_testing_tools(sample_repo):
    res = run_pytest.invoke({"pytest_args": "", "cwd": str(sample_repo)})
    assert "pytest Execution Result" in res

    mvn_res = run_maven.invoke({"target": "test", "cwd": str(sample_repo)})
    assert "Maven" in mvn_res

    gradle_res = run_gradle.invoke({"target": "test", "cwd": str(sample_repo)})
    assert "Gradle" in gradle_res

    npm_res = run_npm.invoke({"script": "test", "cwd": str(sample_repo)})
    assert "npm" in npm_res

    lint_res = run_lint.invoke({"cwd": str(sample_repo)})
    assert "Linter Execution Summary" in lint_res

    fmt_res = run_formatter.invoke({"check_only": True, "cwd": str(sample_repo)})
    assert "Formatter Summary" in fmt_res

def test_doc_tools(sample_repo):
    readme_res = generate_readme.invoke({
        "project_name": "Test Project",
        "description": "Sample test project",
        "setup_instructions": "pip install -e .",
        "cwd": str(sample_repo)
    })
    assert "Successfully generated" in readme_res

    changelog_res = update_changelog.invoke({
        "version": "1.0.0",
        "release_notes": "Initial release features",
        "cwd": str(sample_repo)
    })
    assert "Successfully updated CHANGELOG.md" in changelog_res

    api_docs_res = generate_api_docs.invoke({
        "module_name": "core_module",
        "cwd": str(sample_repo)
    })
    assert "Generated API docs" in api_docs_res

def test_security_tools(sample_repo):
    dep_res = scan_dependencies.invoke({"cwd": str(sample_repo)})
    assert "Security Dependency Audit" in dep_res

    secret_res = secret_scan.invoke({"cwd": str(sample_repo)})
    assert "Secret Scan Summary" in secret_res

    static_res = static_analysis.invoke({"cwd": str(sample_repo)})
    assert "Static AST Code Analysis" in static_res

def test_filesystem_tools():
    patch_res = save_patch.invoke({"task_id": "t1", "patch_content": "diff --git a/b"})
    assert "Saved patch" in patch_res

    report_res = save_report.invoke({"report_name": "sec_audit", "report_summary": "Clean"})
    assert "Saved report" in report_res

    review_res = save_review.invoke({"task_id": "t1", "review_markdown": "# Review PASS"})
    assert "Saved code review" in review_res

    logs_res = save_logs.invoke({"log_name": "exec_log", "content": "Execution finished"})
    assert "Saved execution log" in logs_res

def test_python_interpreter():
    code = "loc = 1500\ncoverage = 85.5\nprint(f'Total LOC: {loc}, Coverage: {coverage}%')"
    res = python_interpreter.invoke({"code": code})
    assert "Total LOC: 1500, Coverage: 85.5%" in res
