# DeepCode AI - Setup & Installation Guide

## System Requirements
- Python 3.12 or higher
- Git 2.30+
- `uv` package manager (recommended) or `pip`
- Docker & Docker Compose (optional for containerized deployment)

---

## Environment Setup

### 1. Repository Setup
```bash
git clone https://github.com/your-org/deepcode-ai.git
cd deepcode-ai
```

### 2. Virtual Environment Creation
Using `uv`:
```bash
uv venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

Using Python `venv`:
```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Installing Dependencies
```bash
# Install core package with dev tools
uv pip install -e .[dev]
```

### 4. Setting Environment Variables
Copy `.env.example` to `.env` and configure credentials:

```bash
cp .env.example .env
```

| Key | Description | Default |
|---|---|---|
| `MODEL_PROVIDER` | LLM provider: `openai`, `anthropic`, `ollama` | `openai` |
| `LLM_MODEL` | Target model name | `gpt-4o` |
| `OPENAI_API_KEY` | OpenAI API secret key | `None` |
| `ANTHROPIC_API_KEY` | Anthropic API secret key | `None` |
| `OLLAMA_BASE_URL` | Ollama endpoint URL | `http://localhost:11434` |
| `GITHUB_TOKEN` | GitHub Personal Access Token | `None` |
| `FILESYSTEM_PATH` | Storage backend path | `.deepcode/storage` |
| `SQLITE_DB_PATH` | SQLite metadata database path | `.deepcode/db/deepcode.db` |
