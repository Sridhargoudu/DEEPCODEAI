"""
FastAPI Server & Real-time WebSockets Gateway for DeepCode Studio.
Exposes workspace file operations, local machine project opening, smart folder resolution, git inspection, terminal streaming, sandbox execution, MCP tools, settings management, and LangGraph agent workflow orchestration.
"""

import os
import re
import shutil
import asyncio
import json
import time
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from deepcode.graph.planner import PlannerOrchestrator
from deepcode.db.database import DatabaseManager
from deepcode.sandbox.manager import DockerSandboxManager
from deepcode.mcp.client import MCPServerClient
from deepcode.tools.git_tools import git_status, git_diff, git_commit, git_checkout, git_branch
from deepcode.config import get_settings, build_router_settings
from deepcode.router import ModelRouter, RouterSettings, RoutingStrategy, RouteMetrics
from deepcode.router.providers import PROVIDER_MODELS, PROVIDER_LABELS, DEFAULT_MODELS
from deepcode.skills import list_skills, get_skill
import deepcode.agents.base as _agent_base

app = FastAPI(
    title="DeepCode Studio API",
    description="Backend API and WebSocket engine for DeepCode Studio AI Native IDE",
    version="1.0.0"
)

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Active Workspace Path State
active_workspace_path: str = os.path.abspath(os.getcwd())

# Initialize Services
db_manager = DatabaseManager()
planner_orchestrator = PlannerOrchestrator()
sandbox_manager = DockerSandboxManager(workspace_path=active_workspace_path)
mcp_client = MCPServerClient()

# Connected WebSocket Clients & Main Event Loop Reference
active_websockets: List[WebSocket] = []
_main_event_loop: Optional[asyncio.AbstractEventLoop] = None


def _schedule_ws_broadcast(event_type: str, data: Dict[str, Any]) -> None:
    """Thread-safe helper to schedule a WebSocket broadcast from worker threads."""
    loop = _main_event_loop
    if loop and loop.is_running():
        asyncio.run_coroutine_threadsafe(broadcast_ws(event_type, data), loop)
        return
    try:
        running_loop = asyncio.get_running_loop()
        asyncio.ensure_future(broadcast_ws(event_type, data), loop=running_loop)
    except RuntimeError:
        pass


# Wire HITL approval requests directly to WebSocket clients so the IDE modal opens in real time
planner_orchestrator.approval.on_approval_requested = lambda payload: _schedule_ws_broadcast(
    "approval:requested", payload
)

# ---------------------------------------------------------------------------
# OmniRoute ModelRouter – initialise from env/settings on startup
# ---------------------------------------------------------------------------
_router = ModelRouter.get_instance()
_router.update_settings(build_router_settings())


async def _metric_ws_broadcast(metrics: RouteMetrics) -> None:
    """Forward router telemetry to all connected WebSocket clients."""
    await broadcast_ws("router:metric", metrics.as_ws_payload())


def _sync_metric_callback(metrics: RouteMetrics) -> None:
    """Sync wrapper that schedules the async broadcast thread-safely."""
    _schedule_ws_broadcast("router:metric", metrics.as_ws_payload())


# Register metric callback so every agent LLM call is broadcast to the IDE
_agent_base.set_metric_callback(_sync_metric_callback)

# ---------------------------------------------------------------------------
# Dynamic Telemetry State (legacy – kept for backward compat)
# ---------------------------------------------------------------------------
telemetry_state: Dict[str, Any] = {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "estimated_cost": 0.0,
    "tool_latencies": {"pytest": 0.0, "ast_search": 0.0, "git_diff": 0.0, "linter": 0.0}
}

# Persistent BYOK Settings File (survives Docker container restarts via deepcode-data volume)
_SETTINGS_FILE = os.path.join(".deepcode", "config", "settings.json")


def _load_persisted_settings() -> Dict[str, Any]:
    try:
        if os.path.exists(_SETTINGS_FILE):
            with open(_SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
    except Exception:
        pass
    return {}


def _save_persisted_settings(data: Dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(_SETTINGS_FILE), exist_ok=True)
        with open(_SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


# In-memory User Runtime Settings (seeded from env/Settings + persisted settings.json)
_startup_settings = get_settings()
_persisted = _load_persisted_settings()
user_settings_cache: Dict[str, Any] = {
    "model_provider": _persisted.get("model_provider") or _startup_settings.model_provider,
    "llm_model": _persisted.get("llm_model") or _startup_settings.llm_model,
    "routing_strategy": _persisted.get("routing_strategy") or _startup_settings.routing_strategy,
    "omniroute_api_key": _persisted.get("omniroute_api_key") or _startup_settings.omniroute_api_key or "",
    "openai_api_key": _persisted.get("openai_api_key") or _startup_settings.openai_api_key or "",
    "anthropic_api_key": _persisted.get("anthropic_api_key") or _startup_settings.anthropic_api_key or "",
    "google_api_key": (
        _persisted.get("google_api_key")
        or _startup_settings.google_api_key
        or _startup_settings.gemini_api_key
        or os.getenv("GEMINI_API_KEY", "")
    ),
    "deepseek_api_key": _persisted.get("deepseek_api_key") or _startup_settings.deepseek_api_key or "",
    "groq_api_key": _persisted.get("groq_api_key") or _startup_settings.groq_api_key or "",
    "ollama_base_url": _persisted.get("ollama_base_url") or _startup_settings.ollama_base_url,
    "agent_overrides": _persisted.get("agent_overrides") or {},
}

async def broadcast_ws(event_type: str, data: Dict[str, Any]):
    """Broadcast JSON payload to all connected WebSocket IDE clients."""
    payload = json.dumps({"type": event_type, "payload": data})
    disconnected = []
    for ws in active_websockets:
        try:
            await ws.send_text(payload)
        except Exception:
            disconnected.append(ws)
    for ws in disconnected:
        if ws in active_websockets:
            active_websockets.remove(ws)


# Pydantic Schemas
class OpenProjectRequest(BaseModel):
    path: str

class FileWriteRequest(BaseModel):
    path: str
    content: str

class FileCreateRequest(BaseModel):
    path: str
    is_directory: bool = False

class FileRenameRequest(BaseModel):
    old_path: str
    new_path: str

class TaskLaunchRequest(BaseModel):
    user_request: str
    skill_id: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None


class ChatMessageInput(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class AgentChatRequest(BaseModel):
    message: str
    history: List[ChatMessageInput] = []
    provider: Optional[str] = None
    model_name: Optional[str] = None

class ApprovalDecisionRequest(BaseModel):
    approval_id: str
    decision: str  # "APPROVED" or "REJECTED"
    feedback: Optional[str] = None

class SandboxExecuteRequest(BaseModel):
    command: str
    timeout: int = 300
    cwd: Optional[str] = None

class SettingsUpdateRequest(BaseModel):
    model_provider: Optional[str] = None
    llm_model: Optional[str] = None
    routing_strategy: Optional[str] = None
    omniroute_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    ollama_base_url: Optional[str] = None
    agent_overrides: Optional[Dict[str, Any]] = None

class GitCommitRequest(BaseModel):
    message: str

class GitCheckoutRequest(BaseModel):
    branch_name: str
    create: bool = False

class GlobalReplaceRequest(BaseModel):
    search_query: str
    replace_query: str


# --- OPEN LOCAL MACHINE PROJECT ENDPOINT WITH SMART DEEP RESOLUTION ---

# Directories never shown in the IDE project browser or recent projects
_IGNORED_SYS_DIRS = {
    "bin", "boot", "dev", "etc", "lib", "lib32", "lib64", "libx32",
    "lost+found", "media", "mnt", "opt", "proc", "root", "run",
    "sbin", "srv", "sys", "tmp", "usr", "var",
    "node_modules", "$RECYCLE.BIN", "AppData", "Application Data",
    "__pycache__", "venv", ".venv", ".next",
}


def _host_home_root() -> str:
    """Return the mounted host home directory when running in Docker, else OS user home."""
    mounted = os.getenv("HOST_HOME_MOUNT", "").strip()
    if mounted and os.path.isdir(mounted):
        return os.path.abspath(mounted)
    return os.path.expanduser("~")


def _translate_host_path(input_clean: str) -> Optional[str]:
    """Translate a Windows path like C:/Users/<user>/Downloads/proj to /host_home/Downloads/proj inside Docker."""
    mounted = os.getenv("HOST_HOME_MOUNT", "").strip()
    if not mounted or not os.path.isdir(mounted):
        return None
    norm = input_clean.replace("\\", "/")
    # Match C:/Users/<username>/<rest>
    import re
    m = re.match(r"^[A-Za-z]:/Users/[^/]+(?:/(.*))?$", norm, flags=re.IGNORECASE)
    if m:
        rest = m.group(1) or ""
        candidate = os.path.normpath(os.path.join(mounted, rest)) if rest else mounted
        if os.path.isdir(candidate):
            return os.path.abspath(candidate)
    return None


def _resolve_project_directory(input_path: str) -> Optional[str]:
    """Smart directory resolver supporting Docker host mount, Windows paths, Desktop, Downloads, and Documents."""
    input_clean = input_path.strip().strip('"').strip("'").replace("\\", "/")
    if not input_clean:
        return None

    # 1. Translate Windows host path when running in Docker
    translated = _translate_host_path(input_clean)
    if translated:
        return translated

    # 2. Check exact path as provided
    input_norm = os.path.normpath(input_clean)
    abs_exact = os.path.abspath(input_norm)
    if os.path.exists(abs_exact) and os.path.isdir(abs_exact):
        return abs_exact

    home_root = _host_home_root()

    # 3. Check direct candidates under host home (or OS home)
    candidates = [
        os.path.join(home_root, input_clean),
        os.path.join(home_root, "Desktop", input_clean),
        os.path.join(home_root, "OneDrive", "Desktop", input_clean),
        os.path.join(home_root, "Downloads", input_clean),
        os.path.join(home_root, "Documents", input_clean),
        os.path.join(home_root, "Projects", input_clean),
        os.path.join(active_workspace_path, input_clean),
        os.path.join(os.path.dirname(active_workspace_path), input_clean),
    ]

    for cand in candidates:
        cand_norm = os.path.normpath(cand)
        if os.path.exists(cand_norm) and os.path.isdir(cand_norm):
            return os.path.abspath(cand_norm)

    # 4. Shallow walk inside host home for matching folder names (depth <= 3)
    target_part = input_clean.rstrip("/").split("/")[-1].lower()
    for root, dirs, _ in os.walk(home_root):
        dirs[:] = [
            d for d in dirs
            if not d.startswith(".") and d not in _IGNORED_SYS_DIRS
        ]
        for d in dirs:
            if d.lower() == target_part:
                candidate_full = os.path.join(root, d)
                if candidate_full.replace("\\", "/").lower().endswith(input_clean.rstrip("/").lower()):
                    return os.path.abspath(candidate_full)
        if root.count(os.sep) - home_root.count(os.sep) >= 3:
            del dirs[:]

    return None


@app.post("/api/workspace/open")
def open_local_project(req: OpenProjectRequest):
    """Open target project directory on the local machine using smart path resolution."""
    global active_workspace_path
    
    resolved_path = _resolve_project_directory(req.path)
    if not resolved_path:
        raise HTTPException(
            status_code=404,
            detail=f"Could not find project directory '{req.path}'. Please provide full path e.g. C:/Users/..."
        )
    
    active_workspace_path = resolved_path
    sandbox_manager.set_workspace_path(resolved_path)
    
    # Fetch tree for new workspace root
    tree = get_workspace_tree(path=resolved_path)
    return {
        "status": "SUCCESS",
        "workspace_path": resolved_path,
        "tree": tree["tree"]
    }

@app.get("/api/workspace/info")
def get_workspace_info():
    """Return active local machine workspace path and dynamic telemetry."""
    tasks = db_manager.list_tasks()
    return {
        "workspace_path": active_workspace_path,
        "tasks_count": len(tasks),
        "telemetry": telemetry_state
    }

@app.get("/api/workspace/dirs")
def list_local_directories(path: Optional[str] = None):
    """Return list of subdirectories for the IDE directory browser, defaulting to host home."""
    home_root = _host_home_root()
    if path:
        translated = _translate_host_path(path)
        target_dir = translated or os.path.abspath(path)
    else:
        target_dir = home_root

    if not os.path.exists(target_dir) or not os.path.isdir(target_dir):
        target_dir = home_root

    subdirs = []
    try:
        for entry in sorted(os.listdir(target_dir), key=lambda s: s.lower()):
            if entry.startswith(".") or entry in _IGNORED_SYS_DIRS:
                continue
            full = os.path.join(target_dir, entry)
            if os.path.isdir(full):
                subdirs.append({
                    "name": entry,
                    "path": full.replace("\\", "/"),
                    "is_directory": True
                })
    except PermissionError:
        pass

    # Prevent navigating above the mounted host root when browsing host_home
    parent_dir = os.path.dirname(target_dir)
    if target_dir == home_root or parent_dir == target_dir:
        parent_out = None
    else:
        parent_out = parent_dir.replace("\\", "/")

    return {
        "current_path": target_dir.replace("\\", "/"),
        "parent_path": parent_out,
        "home_path": home_root.replace("\\", "/"),
        "directories": subdirs
    }

@app.get("/api/workspace/recent")
def get_recent_local_projects():
    """Scan and return detected local projects under host Desktop, Downloads, Documents, and Projects."""
    home_root = _host_home_root()
    search_dirs = [
        os.path.join(home_root, "Desktop"),
        os.path.join(home_root, "OneDrive", "Desktop"),
        os.path.join(home_root, "Downloads"),
        os.path.join(home_root, "Documents"),
        os.path.join(home_root, "Projects"),
    ]

    detected = []
    seen = set()

    for base in search_dirs:
        if os.path.exists(base) and os.path.isdir(base):
            try:
                for entry in sorted(os.listdir(base), key=lambda s: s.lower()):
                    if entry.startswith(".") or entry in _IGNORED_SYS_DIRS:
                        continue
                    full = os.path.join(base, entry)
                    if os.path.isdir(full) and full not in seen:
                        seen.add(full)
                        detected.append({
                            "name": entry,
                            "path": full.replace("\\", "/"),
                            "parent": os.path.basename(base),
                        })
            except PermissionError:
                pass

    return {"projects": detected[:18]}


# --- SETTINGS ENDPOINTS ---

@app.get("/api/settings")
def get_user_settings():
    """Retrieve active provider configuration and key presence flags (never leaks raw secrets)."""
    return {
        "settings": {
            "model_provider": user_settings_cache["model_provider"],
            "llm_model": user_settings_cache["llm_model"],
            "routing_strategy": user_settings_cache["routing_strategy"],
            "ollama_base_url": user_settings_cache["ollama_base_url"],
            "agent_overrides": user_settings_cache["agent_overrides"],
            "omniroute_api_key_set": bool(user_settings_cache["omniroute_api_key"]),
            "openai_api_key_set": bool(user_settings_cache["openai_api_key"]),
            "anthropic_api_key_set": bool(user_settings_cache["anthropic_api_key"]),
            "google_api_key_set": bool(user_settings_cache["google_api_key"]),
            "deepseek_api_key_set": bool(user_settings_cache["deepseek_api_key"]),
            "groq_api_key_set": bool(user_settings_cache["groq_api_key"]),
        }
    }

@app.post("/api/settings")
def update_user_settings(req: SettingsUpdateRequest):
    """Save user API keys, LLM provider choice, routing strategy, and per-agent overrides."""
    if req.model_provider:
        user_settings_cache["model_provider"] = req.model_provider
    if req.llm_model:
        user_settings_cache["llm_model"] = req.llm_model
    if req.routing_strategy:
        user_settings_cache["routing_strategy"] = req.routing_strategy
    if req.omniroute_api_key is not None:
        user_settings_cache["omniroute_api_key"] = req.omniroute_api_key
        os.environ["OMNIROUTE_API_KEY"] = req.omniroute_api_key
    if req.openai_api_key is not None:
        user_settings_cache["openai_api_key"] = req.openai_api_key
        os.environ["OPENAI_API_KEY"] = req.openai_api_key
    if req.anthropic_api_key is not None:
        user_settings_cache["anthropic_api_key"] = req.anthropic_api_key
        os.environ["ANTHROPIC_API_KEY"] = req.anthropic_api_key
    if req.google_api_key is not None:
        user_settings_cache["google_api_key"] = req.google_api_key
        os.environ["GOOGLE_API_KEY"] = req.google_api_key
        os.environ["GEMINI_API_KEY"] = req.google_api_key
    if req.deepseek_api_key is not None:
        user_settings_cache["deepseek_api_key"] = req.deepseek_api_key
        os.environ["DEEPSEEK_API_KEY"] = req.deepseek_api_key
    if req.groq_api_key is not None:
        user_settings_cache["groq_api_key"] = req.groq_api_key
        os.environ["GROQ_API_KEY"] = req.groq_api_key
    if req.ollama_base_url is not None:
        user_settings_cache["ollama_base_url"] = req.ollama_base_url
    if req.agent_overrides is not None:
        user_settings_cache["agent_overrides"] = req.agent_overrides

    # Persist to disk so BYOK settings survive restarts, then sync ModelRouter
    _save_persisted_settings(user_settings_cache)
    _sync_router_from_cache()
    return {"status": "SUCCESS", "settings": get_user_settings()["settings"]}


def _sync_router_from_cache() -> None:
    """Push the current user_settings_cache into the ModelRouter singleton."""
    from deepcode.router.schemas import AgentModelOverride
    cache = user_settings_cache
    omni = cache.get("omniroute_api_key") or None
    overrides_raw: Dict[str, Any] = cache.get("agent_overrides", {})
    parsed_overrides = {}
    for agent_name, ov in overrides_raw.items():
        if isinstance(ov, dict) and ov.get("provider") and ov.get("model"):
            parsed_overrides[agent_name] = AgentModelOverride(
                provider=ov["provider"], model=ov["model"]
            )

    try:
        strategy = RoutingStrategy(cache.get("routing_strategy", "fixed"))
    except ValueError:
        strategy = RoutingStrategy.FIXED

    new_settings = RouterSettings(
        routing_strategy=strategy,
        failover_enabled=(strategy != RoutingStrategy.FIXED),
        default_provider=cache.get("model_provider", "google"),
        default_model=cache.get("llm_model", "gemini-3.8-flash"),
        openai_api_key=cache.get("openai_api_key") or omni or None,
        anthropic_api_key=cache.get("anthropic_api_key") or omni or None,
        google_api_key=cache.get("google_api_key") or os.getenv("GEMINI_API_KEY") or omni or None,
        deepseek_api_key=cache.get("deepseek_api_key") or omni or None,
        groq_api_key=cache.get("groq_api_key") or omni or None,
        ollama_base_url=cache.get("ollama_base_url", "http://localhost:11434"),
        agent_overrides=parsed_overrides,
    )
    _router.update_settings(new_settings)


# Ensure persisted BYOK settings are pushed into ModelRouter immediately on startup
_sync_router_from_cache()


# ---------------------------------------------------------------------------
# OmniRoute router-specific endpoints
# ---------------------------------------------------------------------------

@app.get("/api/router/metrics")
def get_router_metrics():
    """Return aggregated OmniRoute telemetry: tokens, cost, latency, provider breakdown."""
    agg = _router.get_aggregated_metrics()
    return {
        "metrics": agg.dict(exclude={"latest_metrics"}),
        "recent": [m.as_ws_payload() for m in agg.latest_metrics],
    }

@app.get("/api/router/models")
def list_router_models():
    """Return available models grouped by provider for the settings UI."""
    return {
        "providers": PROVIDER_LABELS,
        "models": PROVIDER_MODELS,
        "defaults": DEFAULT_MODELS,
    }

@app.get("/api/router/settings")
def get_router_settings():
    """Return the active OmniRoute ModelRouter configuration."""
    s = _router.get_settings()
    return {
        "routing_strategy": s.routing_strategy,
        "default_provider": s.default_provider,
        "default_model": s.default_model,
        "model_temperature": s.model_temperature,
        "failover_enabled": s.failover_enabled,
        "max_retries": s.max_retries,
        "agent_overrides": {k: v.dict() for k, v in s.agent_overrides.items()},
        "configured_providers": _router._available_providers(),
    }

@app.post("/api/router/settings")
def update_router_settings(payload: Dict[str, Any]):
    """
    Hot-swap OmniRoute routing strategy, per-agent overrides, and provider config.

    Accepts a JSON body with any subset of RouterSettings fields.
    """
    from deepcode.router.schemas import AgentModelOverride

    current = _router.get_settings().dict()
    # Merge payload into current settings
    for key, value in payload.items():
        if key == "agent_overrides" and isinstance(value, dict):
            parsed: Dict[str, Any] = {}
            for agent_name, ov in value.items():
                if isinstance(ov, dict):
                    parsed[agent_name] = AgentModelOverride(**ov)
            current["agent_overrides"] = parsed
        elif key in current:
            current[key] = value

    try:
        new_settings = RouterSettings(**current)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid router settings: {exc}")

    _router.update_settings(new_settings)

    # Mirror back into user_settings_cache
    user_settings_cache["routing_strategy"] = new_settings.routing_strategy
    user_settings_cache["model_provider"] = new_settings.default_provider
    user_settings_cache["llm_model"] = new_settings.default_model
    user_settings_cache["agent_overrides"] = {
        k: v.dict() for k, v in new_settings.agent_overrides.items()
    }

    return {"status": "SUCCESS", "routing_strategy": new_settings.routing_strategy}


# --- WORKSPACE REST ENDPOINTS ---

@app.get("/api/workspace/tree")
def get_workspace_tree(path: Optional[str] = None):
    """Return nested file/folder structure of active local workspace."""
    target_path = os.path.abspath(path or active_workspace_path)
    if not os.path.exists(target_path):
        raise HTTPException(status_code=404, detail="Workspace path not found.")
    
    def build_tree(current_dir: str):
        items = []
        try:
            for entry in sorted(os.listdir(current_dir)):
                if entry in [".git", "__pycache__", ".venv", "node_modules", ".next"]:
                    continue
                entry_path = os.path.join(current_dir, entry)
                is_dir = os.path.isdir(entry_path)
                rel_path = os.path.relpath(entry_path, start=target_path)
                node = {
                    "name": entry,
                    "path": rel_path.replace("\\", "/"),
                    "full_path": entry_path.replace("\\", "/"),
                    "is_directory": is_dir
                }
                if is_dir:
                    node["children"] = build_tree(entry_path)
                else:
                    node["size"] = os.path.getsize(entry_path)
                items.append(node)
        except PermissionError:
            pass
        return items

    return {"workspace_path": target_path, "tree": build_tree(target_path)}

@app.get("/api/workspace/file")
def read_workspace_file(path: str):
    """Read content of target workspace file on local machine."""
    clean_path = path.strip().strip('"').strip("'").replace("\\", "/")
    if os.path.exists(clean_path):
        target = clean_path
    else:
        target = os.path.normpath(os.path.join(active_workspace_path, clean_path))

    if not os.path.exists(target):
        raise HTTPException(status_code=404, detail=f"File not found: '{target}'")
    try:
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        return {"path": path, "full_path": target, "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/workspace/file")
def write_workspace_file(req: FileWriteRequest):
    """Write/save content to target workspace file."""
    clean_path = req.path.strip().strip('"').strip("'").replace("\\", "/")
    target = clean_path if os.path.isabs(clean_path) else os.path.join(active_workspace_path, clean_path)
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(req.content)
        return {"status": "SUCCESS", "path": req.path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/workspace/file/create")
def create_workspace_item(req: FileCreateRequest):
    """Create a new file or directory in workspace."""
    clean_path = req.path.strip().strip('"').strip("'").replace("\\", "/")
    target = clean_path if os.path.isabs(clean_path) else os.path.join(active_workspace_path, clean_path)
    try:
        if req.is_directory:
            os.makedirs(target, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8") as f:
                f.write("")
        return {"status": "SUCCESS", "path": req.path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/workspace/file/rename")
def rename_workspace_item(req: FileRenameRequest):
    """Rename or move file/directory in workspace."""
    old_target = req.old_path if os.path.isabs(req.old_path) else os.path.join(active_workspace_path, req.old_path)
    new_target = req.new_path if os.path.isabs(req.new_path) else os.path.join(active_workspace_path, req.new_path)
    try:
        if not os.path.exists(old_target):
            raise HTTPException(status_code=404, detail="Original path does not exist.")
        shutil.move(old_target, new_target)
        return {"status": "SUCCESS", "old_path": req.old_path, "new_path": req.new_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/workspace/file")
def delete_workspace_item(path: str = Query(...)):
    """Delete target file or directory in workspace."""
    target = path if os.path.isabs(path) else os.path.join(active_workspace_path, path)
    try:
        if not os.path.exists(target):
            raise HTTPException(status_code=404, detail="Path does not exist.")
        if os.path.isdir(target):
            shutil.rmtree(target)
        else:
            os.remove(target)
        return {"status": "SUCCESS", "path": path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/workspace/search")
def global_search(query: str = Query(..., min_length=1), max_results: int = 100):
    """Search text across files in the active workspace."""
    matches: List[Dict[str, Any]] = []
    q_lower = query.lower()
    for root, dirs, files in os.walk(active_workspace_path):
        dirs[:] = [d for d in dirs if d not in [".git", ".venv", "venv", "node_modules", ".next", "__pycache__"]]
        for fname in files:
            fpath = os.path.join(root, fname)
            rel_path = os.path.relpath(fpath, active_workspace_path).replace("\\", "/")
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    for line_no, line in enumerate(f, start=1):
                        if q_lower in line.lower():
                            matches.append({
                                "file": rel_path,
                                "line": line_no,
                                "content": line.strip()[:200],
                            })
                            if len(matches) >= max_results:
                                return {"query": query, "count": len(matches), "matches": matches}
            except Exception:
                continue
    return {"query": query, "count": len(matches), "matches": matches}


@app.post("/api/workspace/search/replace")
def global_search_and_replace(req: GlobalReplaceRequest):
    """Perform multi-file search and replace across workspace."""
    modified_files = []
    for root, _, files in os.walk(active_workspace_path):
        if any(part in root for part in [".git", ".venv", "node_modules", ".next"]):
            continue
        for file in files:
            file_path = os.path.join(root, file)
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                if req.search_query in content:
                    new_content = content.replace(req.search_query, req.replace_query)
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(new_content)
                    modified_files.append(file_path)
            except Exception:
                pass
    return {"status": "SUCCESS", "modified_count": len(modified_files), "modified_files": modified_files}


# --- GIT ENDPOINTS ---

@app.get("/api/workspace/git/status")
def get_git_status():
    """Retrieve git status summary for active local repository."""
    return {"status": git_status.invoke({"cwd": active_workspace_path})}

@app.get("/api/workspace/git/diff")
def get_git_diff(staged: bool = False):
    """Retrieve active git diff."""
    return {"diff": git_diff.invoke({"staged": staged, "cwd": active_workspace_path})}

@app.post("/api/workspace/git/commit")
def commit_git_changes(req: GitCommitRequest):
    """Commit changes with user message."""
    out = git_commit.invoke({"message": req.message, "cwd": active_workspace_path})
    return {"result": out}

@app.post("/api/workspace/git/checkout")
def checkout_git_branch(req: GitCheckoutRequest):
    """Switch or create git branch."""
    out = git_checkout.invoke({"branch_name": req.branch_name, "create": req.create, "cwd": active_workspace_path})
    return {"result": out}


# --- SKILLS ENDPOINTS ---

@app.get("/api/skills")
def api_list_skills():
    """Return all available Markdown skill playbooks from skills/*.md."""
    return {"skills": [s.dict() for s in list_skills()]}


@app.get("/api/skills/{skill_id}")
def api_get_skill(skill_id: str):
    """Return full details and markdown content for a single skill playbook."""
    skill = get_skill(skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail=f"Skill '{skill_id}' not found.")
    return {"skill": skill.dict()}


# --- AGENT & TASK REST ENDPOINTS ---

def _expand_file_mentions(text: str, workspace_path: str, max_chars_per_file: int = 8000) -> tuple[str, List[str]]:
    """Resolve @path/to/file mentions inside a chat or agent prompt against the active workspace."""
    mentions = re.findall(r"@([A-Za-z0-9_./\\-]+)", text)
    attached: List[str] = []
    blocks: List[str] = []
    seen = set()

    for rel in mentions:
        clean_rel = rel.replace("\\", "/").lstrip("/")
        if clean_rel in seen or len(clean_rel) < 2:
            continue
        seen.add(clean_rel)
        candidate = os.path.normpath(os.path.join(workspace_path, clean_rel))
        if not candidate.startswith(os.path.abspath(workspace_path)):
            continue
        if os.path.isfile(candidate):
            try:
                with open(candidate, "r", encoding="utf-8", errors="replace") as f:
                    snippet = f.read(max_chars_per_file)
                attached.append(clean_rel)
                blocks.append(f"### File: `{clean_rel}`\n```\n{snippet}\n```")
            except Exception:
                continue

    if not blocks:
        return text, []
    return f"{text}\n\n--- Referenced Workspace Files ---\n" + "\n\n".join(blocks), attached


@app.get("/api/workspace/git/file-diff")
def get_file_diff(path: str = Query(...)):
    """Return HEAD content and current working-tree content for Monaco DiffEditor."""
    import subprocess
    clean_rel = path.strip().replace("\\", "/").lstrip("/")
    target = os.path.normpath(os.path.join(active_workspace_path, clean_rel))
    if not os.path.exists(target):
        raise HTTPException(status_code=404, detail=f"File not found: {clean_rel}")

    with open(target, "r", encoding="utf-8", errors="replace") as f:
        new_content = f.read()

    old_content = ""
    try:
        res = subprocess.run(
            ["git", "show", f"HEAD:{clean_rel}"],
            cwd=active_workspace_path,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0:
            old_content = res.stdout
    except Exception:
        pass

    return {"path": clean_rel, "old_content": old_content, "new_content": new_content}


@app.post("/api/agents/chat/stream")
async def stream_agent_chat(req: AgentChatRequest):
    """Stream conversational LLM replies token-by-token via Server-Sent Events (SSE)."""
    global _main_event_loop
    _main_event_loop = asyncio.get_running_loop()

    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from deepcode.router import RouterRequest

    _sync_router_from_cache()
    provider = req.provider or user_settings_cache["model_provider"]
    model_name = req.model_name or user_settings_cache["llm_model"]

    enriched_message, attached_files = _expand_file_mentions(req.message, active_workspace_path)
    system_msg = (
        f"You are DeepCode AI, a fast and helpful software engineering assistant inside DeepCode Studio. "
        f"Active workspace: {active_workspace_path}. "
        f"Keep conversational replies concise, clear, and direct."
    )
    messages: List[Any] = [SystemMessage(content=system_msg)]
    for h in req.history[-10:]:
        messages.append(AIMessage(content=h.content) if h.role == "assistant" else HumanMessage(content=h.content))
    messages.append(HumanMessage(content=enriched_message))

    request = RouterRequest(
        messages=messages,
        agent_name="ChatAssistant",
        preferred_provider=provider,
        preferred_model=model_name,
        bind_tools=False,
    )

    async def event_gen():
        t0 = time.time()
        yield f"data: {json.dumps({'type': 'meta', 'provider': provider, 'model': model_name, 'attached_files': attached_files})}\n\n"
        try:
            async for chunk in _router.astream(request):
                if chunk:
                    yield f"data: {json.dumps({'type': 'token', 'text': chunk})}\n\n"
            elapsed_ms = round((time.time() - t0) * 1000, 1)
            yield f"data: {json.dumps({'type': 'done', 'latency_ms': elapsed_ms})}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'error': str(exc)})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.post("/api/agents/chat")
async def direct_agent_chat(req: AgentChatRequest):
    """
    Fast conversational chat endpoint: single direct LLM call with zero multi-agent swarm overhead.
    Ideal for greetings, Q&A, code explanations, and quick guidance.
    """
    global _main_event_loop
    _main_event_loop = asyncio.get_running_loop()

    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from deepcode.router import RouterRequest

    _sync_router_from_cache()
    provider = req.provider or user_settings_cache["model_provider"]
    model_name = req.model_name or user_settings_cache["llm_model"]

    system_msg = (
        f"You are DeepCode AI, a fast and helpful software engineering assistant inside DeepCode Studio. "
        f"Active workspace: {active_workspace_path}. "
        f"Keep conversational replies concise, clear, and direct. "
        f"If the user wants you to run repository analysis, fix bugs, scan security, run tests, review code, "
        f"or update docs autonomously, let them know they can switch to Agent mode or use a skill command "
        f"like /analyze, /fix, /security, /test, /review, /docs."
    )

    enriched_message, _ = _expand_file_mentions(req.message, active_workspace_path)
    messages: List[Any] = [SystemMessage(content=system_msg)]
    for h in req.history[-10:]:
        if h.role == "assistant":
            messages.append(AIMessage(content=h.content))
        else:
            messages.append(HumanMessage(content=h.content))
    messages.append(HumanMessage(content=enriched_message))

    try:
        t0 = time.time()
        request = RouterRequest(
            messages=messages,
            agent_name="ChatAssistant",
            preferred_provider=provider,
            preferred_model=model_name,
            bind_tools=False,
        )
        response = await asyncio.to_thread(_router.route, request)
        elapsed_ms = round((time.time() - t0) * 1000, 1)
        return {
            "reply": response.content,
            "provider": response.metrics.provider,
            "model": response.metrics.model,
            "latency_ms": elapsed_ms,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/agents/task")
async def launch_agent_task(
    req: TaskLaunchRequest,
    x_openai_api_key: Optional[str] = Header(None),
    x_anthropic_api_key: Optional[str] = Header(None),
    x_google_api_key: Optional[str] = Header(None),
    x_model_provider: Optional[str] = Header(None),
    x_model_name: Optional[str] = Header(None)
):
    """Launch autonomous agent task using configured or header-provided user API keys."""
    global _main_event_loop
    _main_event_loop = asyncio.get_running_loop()

    openai_key = req.openai_api_key or x_openai_api_key or user_settings_cache["openai_api_key"]
    anthropic_key = req.anthropic_api_key or x_anthropic_api_key or user_settings_cache["anthropic_api_key"]
    google_key = req.google_api_key or x_google_api_key or user_settings_cache["google_api_key"]
    provider = req.provider or x_model_provider or user_settings_cache["model_provider"]
    model_name = req.model_name or x_model_name or user_settings_cache["llm_model"]

    # Apply runtime-provided keys to environment and ModelRouter
    if openai_key:
        os.environ["OPENAI_API_KEY"] = openai_key
        user_settings_cache["openai_api_key"] = openai_key
    if anthropic_key:
        os.environ["ANTHROPIC_API_KEY"] = anthropic_key
        user_settings_cache["anthropic_api_key"] = anthropic_key
    if google_key:
        os.environ["GOOGLE_API_KEY"] = google_key
        user_settings_cache["google_api_key"] = google_key
    if provider:
        user_settings_cache["model_provider"] = provider
    if model_name:
        user_settings_cache["llm_model"] = model_name

    _sync_router_from_cache()

    enriched_request, attached_files = _expand_file_mentions(req.user_request, active_workspace_path)
    task_id, todo_mgr = planner_orchestrator.plan_task(req.user_request, skill_id=req.skill_id)

    # Broadcast task start to WebSocket clients
    await broadcast_ws("task:created", {
        "task_id": task_id,
        "user_request": req.user_request,
        "skill_id": req.skill_id,
        "attached_files": attached_files,
        "provider": provider,
        "model": model_name,
        "routing_strategy": user_settings_cache["routing_strategy"],
        "todo": [i.dict() for i in todo_mgr.items]
    })

    # Run execution asynchronously off the main event loop
    asyncio.create_task(run_agent_task_async(task_id, enriched_request, todo_mgr, req.skill_id))
    return {
        "task_id": task_id,
        "status": "LAUNCHED",
        "skill_id": req.skill_id,
        "provider": provider,
        "model": model_name,
        "routing_strategy": user_settings_cache["routing_strategy"],
        "todo": [i.dict() for i in todo_mgr.items]
    }

async def run_agent_task_async(
    task_id: str,
    user_request: str,
    todo_mgr: Any = None,
    skill_id: Optional[str] = None,
):
    """Background task running subagents in a worker thread while streaming real-time events."""
    try:
        t0 = time.time()
        await broadcast_ws("agent:log", {"task_id": task_id, "agent": "PlannerOrchestrator", "message": f"Planner starting task `{task_id}`..."})
        result = await asyncio.to_thread(
            planner_orchestrator.execute_plan,
            task_id,
            user_request,
            todo_mgr,
            skill_id,
            active_workspace_path,
            _schedule_ws_broadcast,
        )
        elapsed = round(time.time() - t0, 2)

        # Broadcast aggregated router metrics alongside task completion
        agg = _router.get_aggregated_metrics()
        telemetry_state["prompt_tokens"] = agg.total_prompt_tokens
        telemetry_state["completion_tokens"] = agg.total_completion_tokens
        telemetry_state["estimated_cost"] = agg.total_estimated_cost_usd
        telemetry_state["tool_latencies"]["ast_search"] = elapsed

        await broadcast_ws("task:completed", {
            "task_id": task_id,
            "result": result,
            "elapsed": elapsed,
            "router_metrics": agg.dict(exclude={"latest_metrics"}),
        })
        await broadcast_ws("router:metrics_summary", agg.dict(exclude={"latest_metrics"}))
    except Exception as e:
        await broadcast_ws("task:failed", {"task_id": task_id, "error": str(e)})

@app.get("/api/agents/tasks")
def list_tasks():
    """List task execution records."""
    tasks = db_manager.list_tasks()
    return {"tasks": [t.dict() for t in tasks]}

@app.get("/api/agents/task/{task_id}")
def get_task_detail(task_id: str):
    """Get step history and status for target task."""
    task = db_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    steps = db_manager.get_task_steps(task_id)
    return {"task": task.dict(), "steps": [s.dict() for s in steps]}

@app.get("/api/agents/approvals/pending")
def list_pending_approvals():
    """Return currently awaiting HITL approval requests."""
    return {"approvals": planner_orchestrator.approval.list_pending_approvals()}


@app.post("/api/agents/approval")
async def submit_human_approval(req: ApprovalDecisionRequest):
    """Process human approval decision for restricted agent operations."""
    planner_orchestrator.approval.respond_to_approval(
        approval_id=req.approval_id,
        decision=req.decision,
        feedback=req.feedback
    )
    await broadcast_ws("approval:resolved", {
        "approval_id": req.approval_id,
        "decision": req.decision
    })
    return {"status": "SUCCESS", "approval_id": req.approval_id, "decision": req.decision}


# --- SANDBOX & TERMINAL ENDPOINTS ---

@app.post("/api/sandbox/execute")
def execute_in_sandbox(req: SandboxExecuteRequest):
    """Execute shell command securely inside local machine directory or container."""
    t0 = time.time()
    res = sandbox_manager.execute_command(
        command=req.command,
        timeout=req.timeout,
        cwd=req.cwd or active_workspace_path
    )
    elapsed = round(time.time() - t0, 2)
    if "pytest" in req.command:
        telemetry_state["tool_latencies"]["pytest"] = elapsed
    return res

class MCPServerRegisterRequest(BaseModel):
    server_id: str
    name: Optional[str] = None
    transport: str = "http"
    url: str = ""
    command: str = ""
    args: List[str] = []
    env: Dict[str, str] = {}
    tools: List[str] = []
    description: str = ""


class MCPToolExecuteRequest(BaseModel):
    tool_name: str
    arguments: Dict[str, Any] = {}


@app.get("/api/mcp/servers")
def list_mcp_servers():
    """List registered Model Context Protocol servers and available tools."""
    return {"servers": mcp_client.list_servers()}


@app.post("/api/mcp/servers")
def register_mcp_server(req: MCPServerRegisterRequest):
    """Register or update a persistent MCP server (HTTP/SSE or stdio)."""
    try:
        server = mcp_client.register_server(
            server_id=req.server_id,
            name=req.name,
            transport=req.transport,
            url=req.url,
            command=req.command,
            args=req.args,
            env=req.env,
            tools=req.tools,
            description=req.description,
        )
        return {"status": "SUCCESS", "server": server}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.delete("/api/mcp/servers/{server_id}")
def delete_mcp_server(server_id: str):
    """Remove a registered MCP server."""
    if not mcp_client.remove_server(server_id):
        raise HTTPException(status_code=404, detail=f"MCP server '{server_id}' not found.")
    return {"status": "SUCCESS", "server_id": server_id}


@app.post("/api/mcp/servers/{server_id}/tools")
def discover_mcp_tools(server_id: str):
    """Query a configured MCP server via JSON-RPC tools/list."""
    return mcp_client.list_tools(server_id)


@app.post("/api/mcp/servers/{server_id}/execute")
def execute_mcp_tool(server_id: str, req: MCPToolExecuteRequest):
    """Execute a tool on a configured MCP server via JSON-RPC tools/call."""
    return mcp_client.execute_tool(server_id, req.tool_name, req.arguments)


# --- WEBSOCKET REALTIME STREAM ---

@app.websocket("/ws/ide")
async def ide_websocket_endpoint(websocket: WebSocket):
    """Main bidirectional WebSocket connection for interactive terminal & agent stream."""
    await websocket.accept()
    active_websockets.append(websocket)
    try:
        await websocket.send_text(json.dumps({
            "type": "system:connected",
            "payload": {
                "message": "Connected to DeepCode Studio Realtime Engine",
                "workspace_path": active_workspace_path,
                "telemetry": telemetry_state
            }
        }))

        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                msg_type = msg.get("type")
                payload = msg.get("payload", {})

                if msg_type == "terminal:command":
                    cmd = payload.get("command", "")
                    res = sandbox_manager.execute_command(cmd, cwd=active_workspace_path)
                    output_text = res.get("stdout", "") or res.get("stderr", "") or "Command executed cleanly.\n"
                    await websocket.send_text(json.dumps({
                        "type": "terminal:output",
                        "payload": {
                            "output": output_text,
                            "cwd": res.get("cwd", active_workspace_path),
                            "exit_code": res.get("exit_code", 0)
                        }
                    }))
                elif msg_type == "ping":
                    await websocket.send_text(json.dumps({"type": "pong", "payload": {}}))
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        if websocket in active_websockets:
            active_websockets.remove(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
