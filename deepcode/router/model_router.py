"""
OmniRoute ModelRouter - Universal AI routing layer for DeepCode Studio.

Every LLM call from every subagent flows through this single abstraction.
Provides provider selection, failover, retries, streaming, and telemetry.

Usage
-----
    from deepcode.router import ModelRouter, RouterRequest

    router = ModelRouter.get_instance()

    # Synchronous call
    response = router.route(RouterRequest(messages=messages, agent_name="BugFixer"))

    # Async streaming
    async for chunk in router.astream(RouterRequest(messages=messages, agent_name="FeatureBuilder")):
        print(chunk, end="", flush=True)
"""

from __future__ import annotations

import asyncio
import time
import threading
from collections import deque
from typing import Any, AsyncIterator, Callable, Dict, Iterator, List, Optional, Tuple

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage

from deepcode.logging.logger import logger
from deepcode.router.providers import (
    DEFAULT_MODELS,
    FAILOVER_CHAIN,
    MODEL_CATALOG,
    estimate_cost,
)
from deepcode.router.schemas import (
    AgentModelOverride,
    AggregatedMetrics,
    RouteMetrics,
    RouterRequest,
    RouterResponse,
    RouterSettings,
    RoutingStrategy,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_text_content(content: Any) -> str:
    """Normalize LangChain AIMessage.content (str or list of content blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts) if parts else str(content)
    return str(content)


def _extract_usage(response: Any) -> Tuple[int, int]:
    """Extract (prompt_tokens, completion_tokens) from a LangChain AIMessage."""
    usage = getattr(response, "usage_metadata", None)
    if usage and isinstance(usage, dict):
        return usage.get("input_tokens", 0), usage.get("output_tokens", 0)

    # Fallback: response_metadata from some providers
    meta = getattr(response, "response_metadata", {}) or {}
    token_usage = meta.get("token_usage") or meta.get("usage") or {}
    if isinstance(token_usage, dict):
        prompt = token_usage.get("prompt_tokens") or token_usage.get("input_tokens", 0)
        completion = token_usage.get("completion_tokens") or token_usage.get("output_tokens", 0)
        return int(prompt), int(completion)

    return 0, 0


# ---------------------------------------------------------------------------
# ModelRouter
# ---------------------------------------------------------------------------

class ModelRouter:
    """
    Singleton routing layer that mediates all LangGraph agent LLM calls.

    Key capabilities
    ----------------
    * Provider selection via configurable RoutingStrategy
    * Per-agent model overrides
    * Automatic provider failover with exponential-backoff retries
    * Synchronous ``route()`` and async ``astream()`` interfaces
    * Real-time telemetry: latency, token counts, estimated cost
    * Optional metric broadcast callback for WebSocket push
    """

    _instance: Optional["ModelRouter"] = None
    _lock: threading.Lock = threading.Lock()

    # Rolling window of the last N metric records kept in memory
    _METRICS_WINDOW = 200

    def __init__(self, settings: Optional[RouterSettings] = None) -> None:
        self._settings: RouterSettings = settings or RouterSettings()
        self._metrics: deque[RouteMetrics] = deque(maxlen=self._METRICS_WINDOW)
        self._round_robin_index: int = 0
        self._on_metric: Optional[Callable[[RouteMetrics], None]] = None
        logger.log_decision(
            "ModelRouter",
            f"Initialised with strategy={self._settings.routing_strategy}, "
            f"default={self._settings.default_provider}/{self._settings.default_model}",
        )

    # ------------------------------------------------------------------
    # Singleton access
    # ------------------------------------------------------------------

    @classmethod
    def get_instance(cls) -> "ModelRouter":
        """Return the process-wide singleton, creating it on first call."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = ModelRouter()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Destroy the singleton (useful in tests)."""
        with cls._lock:
            cls._instance = None

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------

    def update_settings(self, settings: RouterSettings) -> None:
        """Hot-swap router configuration at runtime (thread-safe)."""
        with self._lock:
            self._settings = settings
        logger.log_decision(
            "ModelRouter",
            f"Settings updated: strategy={settings.routing_strategy}, "
            f"default={settings.default_provider}/{settings.default_model}",
        )

    def update_settings_partial(self, **kwargs: Any) -> None:
        """Patch individual settings fields without replacing the whole object."""
        with self._lock:
            data = self._settings.model_dump()
            data.update({k: v for k, v in kwargs.items() if v is not None})
            self._settings = RouterSettings(**data)

    def get_settings(self) -> RouterSettings:
        return self._settings

    def set_metric_callback(self, callback: Callable[[RouteMetrics], None]) -> None:
        """Register a callback invoked after every successful or failed LLM call."""
        self._on_metric = callback

    # ------------------------------------------------------------------
    # Public routing interface
    # ------------------------------------------------------------------

    def route(self, request: RouterRequest) -> RouterResponse:
        """
        Route a chat request through the appropriate LLM provider.

        Applies routing strategy, respects per-agent overrides, performs
        retries with exponential backoff, and falls over to the next provider
        on persistent failure. Records full telemetry for every call.
        """
        provider, model = self._select_provider_and_model(request)
        temperature = (
            request.temperature
            if request.temperature is not None
            else self._settings.model_temperature
        )

        response_obj, actual_provider, actual_model, latency_ms, attempt, failover = (
            self._invoke_with_retry(
                messages=request.messages,
                primary_provider=provider,
                primary_model=model,
                temperature=temperature,
                max_retries=self._settings.max_retries,
            )
        )

        prompt_tokens, completion_tokens = _extract_usage(response_obj)
        cost = estimate_cost(actual_model, prompt_tokens, completion_tokens)
        content = _extract_text_content(
            response_obj.content
            if hasattr(response_obj, "content")
            else response_obj
        )

        metrics = RouteMetrics(
            agent_name=request.agent_name,
            provider=actual_provider,
            model=actual_model,
            strategy=self._settings.routing_strategy,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=cost,
            latency_ms=latency_ms,
            attempt=attempt,
            failover_occurred=failover,
            success=True,
        )
        self._record_metric(metrics)
        return RouterResponse(content=content, metrics=metrics)

    def route_raw(self, request: RouterRequest) -> Tuple[Any, RouteMetrics]:
        """
        Like ``route()`` but returns the raw LangChain AIMessage alongside metrics.

        Used by BaseSubagent to access tool_calls on the response object.
        """
        provider, model = self._select_provider_and_model(request)
        temperature = (
            request.temperature
            if request.temperature is not None
            else self._settings.model_temperature
        )

        response_obj, actual_provider, actual_model, latency_ms, attempt, failover = (
            self._invoke_with_retry(
                messages=request.messages,
                primary_provider=provider,
                primary_model=model,
                temperature=temperature,
                max_retries=self._settings.max_retries,
                bind_tools=request.bind_tools,
                tool_list=getattr(request, "_tool_list", None),
            )
        )

        prompt_tokens, completion_tokens = _extract_usage(response_obj)
        cost = estimate_cost(actual_model, prompt_tokens, completion_tokens)

        metrics = RouteMetrics(
            agent_name=request.agent_name,
            provider=actual_provider,
            model=actual_model,
            strategy=self._settings.routing_strategy,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=cost,
            latency_ms=latency_ms,
            attempt=attempt,
            failover_occurred=failover,
            success=True,
        )
        self._record_metric(metrics)
        return response_obj, metrics

    async def astream(self, request: RouterRequest) -> AsyncIterator[str]:
        """
        Async generator that streams response chunks from the selected provider.

        Falls back to returning the full response as a single chunk when the
        provider or model does not support streaming.
        """
        provider, model = self._select_provider_and_model(request)
        temperature = (
            request.temperature
            if request.temperature is not None
            else self._settings.model_temperature
        )

        llm = self._build_llm(provider, model, temperature)
        t0 = time.monotonic()
        content_chunks: List[str] = []

        try:
            async for chunk in llm.astream(request.messages):
                text = _extract_text_content(chunk.content if hasattr(chunk, "content") else chunk)
                content_chunks.append(text)
                yield text

            latency_ms = (time.monotonic() - t0) * 1000
            # Estimate tokens from accumulated content (exact counts unavailable mid-stream)
            full_content = "".join(content_chunks)
            approx_completion = max(1, len(full_content.split()))
            approx_prompt = sum(
                len(str(m.content).split()) for m in request.messages
                if hasattr(m, "content")
            )
            cost = estimate_cost(model, approx_prompt, approx_completion)
            metrics = RouteMetrics(
                agent_name=request.agent_name,
                provider=provider,
                model=model,
                strategy=self._settings.routing_strategy,
                prompt_tokens=approx_prompt,
                completion_tokens=approx_completion,
                total_tokens=approx_prompt + approx_completion,
                estimated_cost_usd=cost,
                latency_ms=latency_ms,
                success=True,
            )
            self._record_metric(metrics)

        except Exception as exc:
            logger.log_failure("ModelRouter", f"Stream failed for {provider}/{model}: {exc}")
            # Fallback: synchronous route then yield full content
            response = self.route(request)
            yield response.content

    # ------------------------------------------------------------------
    # Provider selection
    # ------------------------------------------------------------------

    def _select_provider_and_model(
        self, request: RouterRequest
    ) -> Tuple[str, str]:
        """Apply routing strategy and per-agent overrides to choose provider+model."""
        settings = self._settings

        # 1. Per-agent override takes highest precedence
        override: Optional[AgentModelOverride] = settings.agent_overrides.get(request.agent_name)
        if override:
            return override.provider, override.model

        # 2. Explicit preferred provider/model on the request
        if request.preferred_provider and request.preferred_model:
            return request.preferred_provider, request.preferred_model
        if request.preferred_provider:
            default_model = DEFAULT_MODELS.get(request.preferred_provider, settings.default_model)
            return request.preferred_provider, default_model

        # 3. Strategy-based selection
        strategy = settings.routing_strategy

        if strategy == RoutingStrategy.FIXED:
            return settings.default_provider, settings.default_model

        available = self._available_providers()
        if not available:
            return settings.default_provider, settings.default_model

        if strategy == RoutingStrategy.COST_OPTIMIZED:
            return self._cheapest_provider(available)

        if strategy == RoutingStrategy.LATENCY_OPTIMIZED:
            return self._fastest_provider(available)

        if strategy == RoutingStrategy.QUALITY_OPTIMIZED:
            return self._best_quality_provider(available)

        if strategy == RoutingStrategy.ROUND_ROBIN:
            return self._round_robin_provider(available)

        # FAILOVER / default: use the configured default
        return settings.default_provider, settings.default_model

    def _available_providers(self) -> List[str]:
        """Return providers that have a valid API key (or are local like Ollama)."""
        s = self._settings
        available: List[str] = []
        if s.openai_api_key:
            available.append("openai")
        if s.anthropic_api_key:
            available.append("anthropic")
        if s.google_api_key:
            available.append("google")
        if s.deepseek_api_key:
            available.append("deepseek")
        if s.groq_api_key:
            available.append("groq")
        available.append("ollama")  # always available locally
        return available

    def _has_key(self, provider: str) -> bool:
        """Return True if the provider has a configured API key or is local."""
        s = self._settings
        return {
            "openai":    bool(s.openai_api_key),
            "anthropic": bool(s.anthropic_api_key),
            "google":    bool(s.google_api_key),
            "deepseek":  bool(s.deepseek_api_key),
            "groq":      bool(s.groq_api_key),
            "ollama":    True,
        }.get(provider, False)

    def _cheapest_provider(self, available: List[str]) -> Tuple[str, str]:
        best_provider, best_model, best_cost = available[0], DEFAULT_MODELS.get(available[0], ""), float("inf")
        for prov in available:
            model = DEFAULT_MODELS.get(prov, "")
            spec = MODEL_CATALOG.get(model)
            if spec:
                # Cost = input + output for a typical 1000-token request
                avg_cost = (spec.cost_per_1m_input + spec.cost_per_1m_output) / 2_000
                if avg_cost < best_cost:
                    best_cost = avg_cost
                    best_provider = prov
                    best_model = model
        return best_provider, best_model

    def _fastest_provider(self, available: List[str]) -> Tuple[str, str]:
        best_provider, best_model, best_latency = available[0], DEFAULT_MODELS.get(available[0], ""), float("inf")
        for prov in available:
            model = DEFAULT_MODELS.get(prov, "")
            spec = MODEL_CATALOG.get(model)
            if spec and spec.avg_latency_ms < best_latency:
                best_latency = spec.avg_latency_ms
                best_provider = prov
                best_model = model
        return best_provider, best_model

    def _best_quality_provider(self, available: List[str]) -> Tuple[str, str]:
        best_provider, best_model, best_quality = available[0], DEFAULT_MODELS.get(available[0], ""), -1.0
        for prov in available:
            model = DEFAULT_MODELS.get(prov, "")
            spec = MODEL_CATALOG.get(model)
            if spec and spec.quality_score > best_quality:
                best_quality = spec.quality_score
                best_provider = prov
                best_model = model
        return best_provider, best_model

    def _round_robin_provider(self, available: List[str]) -> Tuple[str, str]:
        with self._lock:
            idx = self._round_robin_index % len(available)
            self._round_robin_index += 1
        provider = available[idx]
        return provider, DEFAULT_MODELS.get(provider, "")

    # ------------------------------------------------------------------
    # LLM construction
    # ------------------------------------------------------------------

    def _build_llm(
        self,
        provider: str,
        model: str,
        temperature: float,
        tools: Optional[List[Any]] = None,
    ) -> BaseChatModel:
        """Instantiate a LangChain chat model for the specified provider."""
        s = self._settings

        if provider == "openai":
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=model,
                temperature=temperature,
                api_key=s.openai_api_key or "mock-openai-key",
            )

        elif provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            llm = ChatAnthropic(
                model_name=model,
                temperature=temperature,
                api_key=s.anthropic_api_key or "mock-anthropic-key",
            )

        elif provider == "google":
            from langchain_google_genai import ChatGoogleGenerativeAI
            import os
            api_key = s.google_api_key or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError(
                    "Missing Google Gemini API key. Set GOOGLE_API_KEY or GEMINI_API_KEY in .env or IDE Settings."
                )
            llm = ChatGoogleGenerativeAI(
                model=model,
                temperature=temperature,
                google_api_key=api_key,
            )

        elif provider == "deepseek":
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=model,
                temperature=temperature,
                api_key=s.deepseek_api_key or "mock-deepseek-key",
                base_url="https://api.deepseek.com/v1",
            )

        elif provider == "groq":
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model=model,
                temperature=temperature,
                api_key=s.groq_api_key or "mock-groq-key",
                base_url="https://api.groq.com/openai/v1",
            )

        elif provider == "ollama":
            from langchain_ollama import ChatOllama
            llm = ChatOllama(
                model=model,
                temperature=temperature,
                base_url=s.ollama_base_url,
            )

        else:
            raise ValueError(f"ModelRouter: unknown provider '{provider}'")

        if tools:
            llm = llm.bind_tools(tools)

        return llm

    # ------------------------------------------------------------------
    # Retry / failover
    # ------------------------------------------------------------------

    def _invoke_with_retry(
        self,
        messages: List[BaseMessage],
        primary_provider: str,
        primary_model: str,
        temperature: float,
        max_retries: int = 3,
        bind_tools: bool = False,
        tool_list: Optional[List[Any]] = None,
    ) -> Tuple[Any, str, str, float, int, bool]:
        """
        Attempt LLM invocation with retries and automatic provider failover.

        Returns
        -------
        (response, actual_provider, actual_model, latency_ms, attempt, failover_occurred)
        """
        s = self._settings

        # Build ordered list: primary first, then failover chain (skipped in FIXED strategy)
        candidates: List[Tuple[str, str]] = [(primary_provider, primary_model)]
        if s.failover_enabled and s.routing_strategy != RoutingStrategy.FIXED:
            for fp in FAILOVER_CHAIN:
                if fp != primary_provider and self._has_key(fp):
                    candidates.append((fp, DEFAULT_MODELS.get(fp, "")))

        last_error: Optional[Exception] = None
        failover_occurred = False

        for provider_idx, (provider, model) in enumerate(candidates):
            if provider_idx > 0:
                failover_occurred = True
                logger.log_recovery(
                    "ModelRouter",
                    f"Failing over to {provider}/{model}",
                    attempt=provider_idx,
                )

            for attempt in range(1, max_retries + 1):
                try:
                    tools = tool_list if bind_tools and tool_list else None
                    llm = self._build_llm(provider, model, temperature, tools=tools)
                    t0 = time.monotonic()
                    response = llm.invoke(messages)
                    latency_ms = (time.monotonic() - t0) * 1000
                    return response, provider, model, latency_ms, attempt, failover_occurred

                except Exception as exc:
                    last_error = exc
                    err_str = str(exc)
                    logger.log_failure(
                        "ModelRouter",
                        f"Attempt {attempt}/{max_retries} failed for {provider}/{model}: {err_str}",
                    )
                    # Fail fast on non-retryable errors (quota exhausted, auth, invalid/deprecated model)
                    non_retryable = any(
                        token in err_str.upper()
                        for token in (
                            "RESOURCE_EXHAUSTED",
                            "QUOTA EXCEEDED",
                            "PERMISSION_DENIED",
                            "UNAUTHENTICATED",
                            "API_KEY_INVALID",
                            "INVALID_API_KEY",
                            "NOT_FOUND",
                        )
                    )
                    if non_retryable:
                        break
                    if attempt < max_retries:
                        delay = s.retry_delay_base_seconds * (2 ** (attempt - 1))
                        time.sleep(delay)

        raise RuntimeError(
            f"ModelRouter: all providers and retries exhausted. Last error: {last_error}"
        )

    # ------------------------------------------------------------------
    # Telemetry
    # ------------------------------------------------------------------

    def _record_metric(self, metrics: RouteMetrics) -> None:
        """Store metric record and invoke the registered broadcast callback."""
        self._metrics.append(metrics)
        if self._on_metric:
            try:
                self._on_metric(metrics)
            except Exception:
                pass  # never crash the agent on metric delivery failure

    def get_aggregated_metrics(self) -> AggregatedMetrics:
        """Compute and return rolling aggregated telemetry across all recorded requests."""
        records = list(self._metrics)
        if not records:
            return AggregatedMetrics()

        total_prompt = sum(r.prompt_tokens for r in records)
        total_completion = sum(r.completion_tokens for r in records)
        total_cost = sum(r.estimated_cost_usd for r in records)
        avg_latency = sum(r.latency_ms for r in records) / len(records)
        failovers = sum(1 for r in records if r.failover_occurred)
        successes = sum(1 for r in records if r.success)

        by_provider: Dict[str, int] = {}
        by_agent: Dict[str, int] = {}
        for r in records:
            by_provider[r.provider] = by_provider.get(r.provider, 0) + 1
            by_agent[r.agent_name] = by_agent.get(r.agent_name, 0) + 1

        return AggregatedMetrics(
            total_requests=len(records),
            total_prompt_tokens=total_prompt,
            total_completion_tokens=total_completion,
            total_tokens=total_prompt + total_completion,
            total_estimated_cost_usd=round(total_cost, 6),
            avg_latency_ms=round(avg_latency, 2),
            total_failovers=failovers,
            success_rate=round(successes / len(records), 4),
            requests_by_provider=by_provider,
            requests_by_agent=by_agent,
            latest_metrics=records[-20:],
        )

    def get_recent_metrics(self, n: int = 20) -> List[RouteMetrics]:
        """Return the most recent N metric records."""
        return list(self._metrics)[-n:]
