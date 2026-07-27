"""
Repository navigation and code manipulation tools.
"""

import os
import re
from pathlib import Path
from typing import List, Optional, Dict, Any
from langchain_core.tools import tool
from deepcode.logging.logger import logger

@tool
def read_repository(root_path: str = ".") -> str:
    """
    Scan a repository structure, build project file map, detect languages, frameworks, and package managers.
    """
    logger.log_tool_call("read_repository", {"root_path": root_path})
    target = Path(root_path).resolve()
    if not target.exists():
        return f"Error: Repository path '{root_path}' does not exist."

    files_list = []
    languages = set()
    frameworks = set()
    package_managers = set()

    for root, dirs, files in os.walk(target):
        # Skip hidden & venv directories
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("venv", "__pycache__", "node_modules", "dist", "build")]
        for file in files:
            rel_path = os.path.relpath(os.path.join(root, file), target)
            files_list.append(rel_path)

            ext = os.path.splitext(file)[1].lower()
            if ext == ".py":
                languages.add("Python")
            elif ext in (".js", ".jsx"):
                languages.add("JavaScript")
            elif ext in (".ts", ".tsx"):
                languages.add("TypeScript")
            elif ext == ".java":
                languages.add("Java")
            elif ext == ".go":
                languages.add("Go")

            # Framework / Package Manager detection
            if file == "pyproject.toml" or file == "requirements.txt":
                package_managers.add("pip/uv/poetry")
            elif file == "package.json":
                package_managers.add("npm/yarn/pnpm")
            elif file == "pom.xml":
                package_managers.add("Maven")
            elif file == "build.gradle":
                package_managers.add("Gradle")

    summary = [
        f"=== Repository Scan Summary for '{target.name}' ===",
        f"Total Files Scanned: {len(files_list)}",
        f"Detected Languages: {', '.join(sorted(languages)) if languages else 'Unknown'}",
        f"Package Managers: {', '.join(sorted(package_managers)) if package_managers else 'None detected'}",
        "\nTop File Tree (up to 30 items):",
        "\n".join(files_list[:30])
    ]
    if len(files_list) > 30:
        summary.append(f"... and {len(files_list) - 30} more files.")

    return "\n".join(summary)

@tool
def search_files(pattern: str, root_path: str = ".") -> str:
    """
    Search for files matching a glob pattern or string query in the target directory.
    """
    logger.log_tool_call("search_files", {"pattern": pattern, "root_path": root_path})
    target = Path(root_path).resolve()
    matches = []
    
    # Try literal substring search or regex
    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("venv", "__pycache__", "node_modules")]
        for file in files:
            rel_path = os.path.relpath(os.path.join(root, file), target)
            if pattern.lower() in rel_path.lower() or pattern in file:
                matches.append(rel_path)

    if not matches:
        return f"No files matching pattern '{pattern}' found in '{root_path}'."
    return f"Found {len(matches)} matching files:\n" + "\n".join(matches[:50])

@tool
def read_file(file_path: str, start_line: Optional[int] = None, end_line: Optional[int] = None) -> str:
    """
    Read the contents of a specific file from disk with optional line range limits.
    """
    logger.log_tool_call("read_file", {"file_path": file_path, "start_line": start_line, "end_line": end_line})
    target = Path(file_path)
    if not target.exists():
        return f"Error: File '{file_path}' does not exist."

    try:
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        total_lines = len(lines)
        s = (start_line - 1) if start_line and start_line > 0 else 0
        e = end_line if end_line and end_line <= total_lines else total_lines

        selected_lines = lines[s:e]
        content = "".join(selected_lines)
        return f"--- File: {file_path} (Lines {s+1} to {e} of {total_lines}) ---\n{content}"
    except Exception as ex:
        return f"Error reading file '{file_path}': {str(ex)}"

@tool
def write_file(file_path: str, content: str) -> str:
    """
    Create a new file with the specified content. Parent directories will be created automatically.
    """
    logger.log_tool_call("write_file", {"file_path": file_path})
    target = Path(file_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully created and wrote file '{file_path}' ({len(content)} bytes)."
    except Exception as ex:
        return f"Error writing to file '{file_path}': {str(ex)}"

@tool
def update_file(file_path: str, target_content: str, replacement_content: str) -> str:
    """
    Update an existing file by replacing target_content with replacement_content.
    """
    logger.log_tool_call("update_file", {"file_path": file_path})
    target = Path(file_path)
    if not target.exists():
        return f"Error: Cannot update non-existent file '{file_path}'."

    try:
        with open(target, "r", encoding="utf-8") as f:
            original = f.read()

        if target_content not in original:
            return f"Error: target_content not found in '{file_path}'."

        updated = original.replace(target_content, replacement_content, 1)
        with open(target, "w", encoding="utf-8") as f:
            f.write(updated)
        return f"Successfully updated '{file_path}'."
    except Exception as ex:
        return f"Error updating file '{file_path}': {str(ex)}"

@tool
def search_symbol(symbol_name: str, root_path: str = ".") -> str:
    """
    Search codebase for occurrences of symbol definitions (classes, functions, variables).
    """
    logger.log_tool_call("search_symbol", {"symbol_name": symbol_name, "root_path": root_path})
    target = Path(root_path).resolve()
    results = []

    pattern = re.compile(rf"\b(class|def|function|const|let|var|interface|type|struct)\s+{re.escape(symbol_name)}\b")

    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("venv", "__pycache__", "node_modules")]
        for file in files:
            if not file.endswith((".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".c", ".cpp", ".rs")):
                continue
            full_path = Path(root) / file
            rel_path = os.path.relpath(full_path, target)
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    for idx, line in enumerate(f, 1):
                        if pattern.search(line) or symbol_name in line:
                            results.append(f"{rel_path}:{idx}: {line.strip()}")
            except Exception:
                continue

    if not results:
        return f"No symbols matching '{symbol_name}' found."
    return f"Found {len(results)} references to '{symbol_name}':\n" + "\n".join(results[:40])
