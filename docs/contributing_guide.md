# DeepCode AI - Contributing Guidelines

We welcome contributions to DeepCode AI!

## Code Quality Standards
- **Python Version**: Python 3.12+
- **Code Style**: PEP 8 compliance, formatted with `black` and checked with `ruff`.
- **Test Coverage**: All pull requests must maintain or increase test coverage above 80%.

## Development Workflow
1. Fork and clone repository.
2. Create feature branch: `git checkout -b feature/awesome-tool`.
3. Install dev dependencies: `uv pip install -e .[dev]`.
4. Run test suite: `pytest --cov=deepcode`.
5. Submit Pull Request with detailed description of changes.
