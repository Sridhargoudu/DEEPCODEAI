# DeepCode AI - Troubleshooting & Debugging Guide

## Frequently Encountered Issues

### 1. Provider API Key Missing
**Symptom**: `ValueError: Unsupported LLM provider` or authentication failure.
**Solution**: Verify `.env` has correct provider set (`MODEL_PROVIDER=openai`) and valid key (`OPENAI_API_KEY=sk-...`).

### 2. Git Permission Errors
**Symptom**: `Git execution error: fatal: not a git repository`.
**Solution**: Run `git init` inside target project folder before attempting git tools.

### 3. SQLite Locking Issues
**Symptom**: `sqlite3.OperationalError: database is locked`.
**Solution**: Ensure multi-threaded accesses go through `DatabaseManager.get_connection()` which opens per-transaction connections.

### 4. Subagent Failure Logging
Check raw structured logs saved under `.deepcode/storage/logs/` or check task metadata table in SQLite database (`.deepcode/db/deepcode.db`).
