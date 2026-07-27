"""
Tests for the OmniRoute ModelRouter layer.

Covers routing strategy selection, per-agent overrides, failover logic,
telemetry recording, and streaming – all with mocked LLM providers.
"""

from __future__ import annotations

import asyncio
from typing import Any, AsyncIterator, List
from unittest.mock import MagicMock, patch, AsyncMock

import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from deepcode.router.model_router import ModelRouter
from deepcode.router.schemas import (
    AgentModelOverride,
    AggregatedMetrics,
    RouteMetrics,
    RouterRequest,
    RouterSettings,
    RoutingStrategy,
)
from deepcode.router.providers import estimate_cost, PROVIDER_MODELS


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_router():
    """Destroy the ModelRouter singleton before every test for isolation."""
    ModelRouter.reset_instance()
    yield
    ModelRouter.reset_instance()


def _make_ai_response(content: str = "test response", prompt_tokens: int = 10, completion_tokens: int = 20) -> AIMessage:
    """Build a mock AIMessage with usage metadata."""
    msg = AIMessage(content=content)
    msg.usage_metadata = {
        "input_tokens": prompt_tokens,
        "output_tokens": completion_tokens,
    }
    return msg


def _make_settings(**kwargs) -> RouterSettings:
    """Create RouterSettings with an OpenAI key by default so tests have at least one available provider."""
    defaults = dict(
        openai_api_key="sk-test-key",
        routing_strategy=RoutingStrategy.FIXED,
        default_provider="openai",
        default_model="gpt-4o",
        failover_enabled=False,
    )
    defaults.update(kwargs)
    return RouterSettings(**defaults)


# ---------------------------------------------------------------------------
# Provider selection / routing strategy tests
# ---------------------------------------------------------------------------

class TestRoutingStrategy:
    """Unit tests for provider+model selection logic per strategy."""

    def test_fixed_strategy_returns_default(self):
        router = ModelRouter(_make_settings(routing_strategy=RoutingStrategy.FIXED))
        request = RouterRequest(messages=[], agent_name="test")
        provider, model = router._select_provider_and_model(request)
        assert provider == "openai"
        assert model == "gpt-4o"

    def test_per_agent_override_takes_precedence(self):
        settings = _make_settings(
            routing_strategy=RoutingStrategy.FIXED,
            agent_overrides={"BugFixer": AgentModelOverride(provider="anthropic", model="claude-3-haiku-20240307")},
        )
        router = ModelRouter(settings)
        request = RouterRequest(messages=[], agent_name="BugFixer")
        provider, model = router._select_provider_and_model(request)
        assert provider == "anthropic"
        assert model == "claude-3-haiku-20240307"

    def test_preferred_provider_on_request_overrides_strategy(self):
        router = ModelRouter(_make_settings(routing_strategy=RoutingStrategy.FIXED))
        request = RouterRequest(messages=[], agent_name="test", preferred_provider="ollama", preferred_model="llama3")
        provider, model = router._select_provider_and_model(request)
        assert provider == "ollama"
        assert model == "llama3"

    def test_cost_optimized_selects_cheapest(self):
        settings = _make_settings(
            routing_strategy=RoutingStrategy.COST_OPTIMIZED,
            groq_api_key="gsk-test",  # Groq is cheap
        )
        router = ModelRouter(settings)
        request = RouterRequest(messages=[], agent_name="test")
        provider, model = router._select_provider_and_model(request)
        # Ollama (free) or Groq (very cheap) should win over OpenAI
        assert provider in ("ollama", "groq", "deepseek")

    def test_latency_optimized_selects_fastest(self):
        settings = _make_settings(
            routing_strategy=RoutingStrategy.LATENCY_OPTIMIZED,
            groq_api_key="gsk-test",
        )
        router = ModelRouter(settings)
        request = RouterRequest(messages=[], agent_name="test")
        provider, model = router._select_provider_and_model(request)
        # Groq has the lowest avg_latency_ms in the catalog
        assert provider == "groq"

    def test_quality_optimized_selects_best(self):
        settings = _make_settings(
            routing_strategy=RoutingStrategy.QUALITY_OPTIMIZED,
            anthropic_api_key="sk-ant-test",
        )
        router = ModelRouter(settings)
        request = RouterRequest(messages=[], agent_name="test")
        provider, _ = router._select_provider_and_model(request)
        # claude-3-opus has quality_score=9.5, same as gpt-4o – either is acceptable
        assert provider in ("openai", "anthropic")

    def test_round_robin_cycles(self):
        settings = _make_settings(
            routing_strategy=RoutingStrategy.ROUND_ROBIN,
            anthropic_api_key="sk-ant-test",
            groq_api_key="gsk-test",
        )
        router = ModelRouter(settings)
        request = RouterRequest(messages=[], agent_name="test")
        providers_seen = set()
        for _ in range(6):
            p, _ = router._select_provider_and_model(request)
            providers_seen.add(p)
        # Over 6 calls we should see more than 1 provider
        assert len(providers_seen) > 1


# ---------------------------------------------------------------------------
# LLM invocation tests
# ---------------------------------------------------------------------------

class TestRouteInvocation:
    """Tests for synchronous route() with mocked LLM."""

    def test_route_returns_content_and_metrics(self):
        router = ModelRouter(_make_settings())
        fake_response = _make_ai_response("Hello from gpt-4o", 15, 25)

        with patch.object(router, "_build_llm") as mock_build:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = fake_response
            mock_build.return_value = mock_llm

            request = RouterRequest(messages=[HumanMessage(content="Hi")], agent_name="TestAgent")
            result = router.route(request)

        assert result.content == "Hello from gpt-4o"
        assert result.metrics.agent_name == "TestAgent"
        assert result.metrics.prompt_tokens == 15
        assert result.metrics.completion_tokens == 25
        assert result.metrics.total_tokens == 40
        assert result.metrics.success is True
        assert result.metrics.provider == "openai"

    def test_route_records_metric_in_history(self):
        router = ModelRouter(_make_settings())
        fake_response = _make_ai_response()

        with patch.object(router, "_build_llm") as mock_build:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = fake_response
            mock_build.return_value = mock_llm

            router.route(RouterRequest(messages=[HumanMessage(content="x")], agent_name="A"))
            router.route(RouterRequest(messages=[HumanMessage(content="y")], agent_name="B"))

        records = router.get_recent_metrics(10)
        assert len(records) == 2
        assert records[0].agent_name == "A"
        assert records[1].agent_name == "B"

    def test_metric_callback_is_invoked(self):
        router = ModelRouter(_make_settings())
        captured: List[RouteMetrics] = []
        router.set_metric_callback(captured.append)

        fake_response = _make_ai_response()
        with patch.object(router, "_build_llm") as mock_build:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = fake_response
            mock_build.return_value = mock_llm

            router.route(RouterRequest(messages=[HumanMessage(content="x")], agent_name="X"))

        assert len(captured) == 1
        assert captured[0].agent_name == "X"


# ---------------------------------------------------------------------------
# Retry and failover tests
# ---------------------------------------------------------------------------

class TestRetryAndFailover:
    """Tests for the retry-with-backoff and provider failover mechanism."""

    def test_retry_on_transient_error(self):
        router = ModelRouter(_make_settings(max_retries=3, retry_delay_base_seconds=0.0))
        fake_response = _make_ai_response("ok")
        call_count = 0

        def flaky_invoke(messages):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("Transient error")
            return fake_response

        with patch.object(router, "_build_llm") as mock_build:
            mock_llm = MagicMock()
            mock_llm.invoke.side_effect = flaky_invoke
            mock_build.return_value = mock_llm

            result = router.route(RouterRequest(messages=[HumanMessage(content="x")], agent_name="test"))

        assert result.content == "ok"
        assert result.metrics.attempt == 3

    def test_failover_to_next_provider_on_exhausted_retries(self):
        settings = RouterSettings(
            openai_api_key="sk-test",
            anthropic_api_key="sk-ant-test",
            routing_strategy=RoutingStrategy.FIXED,
            default_provider="openai",
            default_model="gpt-4o",
            max_retries=1,
            retry_delay_base_seconds=0.0,
            failover_enabled=True,
        )
        router = ModelRouter(settings)
        fake_response = _make_ai_response("fallback response")

        def build_side_effect(provider, model, temperature, tools=None):
            mock = MagicMock()
            if provider == "openai":
                mock.invoke.side_effect = RuntimeError("OpenAI down")
            else:
                mock.invoke.return_value = fake_response
            return mock

        with patch.object(router, "_build_llm", side_effect=build_side_effect):
            result = router.route(RouterRequest(messages=[HumanMessage(content="x")], agent_name="test"))

        assert result.content == "fallback response"
        assert result.metrics.failover_occurred is True

    def test_raises_when_all_providers_fail(self):
        settings = RouterSettings(
            openai_api_key="sk-test",
            routing_strategy=RoutingStrategy.FIXED,
            default_provider="openai",
            default_model="gpt-4o",
            max_retries=1,
            retry_delay_base_seconds=0.0,
            failover_enabled=False,
        )
        router = ModelRouter(settings)

        with patch.object(router, "_build_llm") as mock_build:
            mock_llm = MagicMock()
            mock_llm.invoke.side_effect = RuntimeError("always fails")
            mock_build.return_value = mock_llm

            with pytest.raises(RuntimeError, match="all providers and retries exhausted"):
                router.route(RouterRequest(messages=[HumanMessage(content="x")], agent_name="test"))


# ---------------------------------------------------------------------------
# Aggregated metrics tests
# ---------------------------------------------------------------------------

class TestAggregatedMetrics:
    """Tests for telemetry aggregation."""

    def _make_metric(self, agent="A", provider="openai", model="gpt-4o",
                     prompt=10, completion=20, latency=500.0, cost=0.001) -> RouteMetrics:
        return RouteMetrics(
            agent_name=agent, provider=provider, model=model,
            strategy="fixed",
            prompt_tokens=prompt, completion_tokens=completion,
            total_tokens=prompt + completion,
            estimated_cost_usd=cost, latency_ms=latency,
        )

    def test_empty_metrics_returns_defaults(self):
        router = ModelRouter(_make_settings())
        agg = router.get_aggregated_metrics()
        assert agg.total_requests == 0
        assert agg.total_tokens == 0

    def test_aggregation_sums_correctly(self):
        router = ModelRouter(_make_settings())
        router._metrics.append(self._make_metric(prompt=10, completion=20, latency=400.0))
        router._metrics.append(self._make_metric(agent="B", provider="anthropic", prompt=5, completion=15, latency=600.0))

        agg = router.get_aggregated_metrics()
        assert agg.total_requests == 2
        assert agg.total_prompt_tokens == 15
        assert agg.total_completion_tokens == 35
        assert agg.total_tokens == 50
        assert agg.avg_latency_ms == pytest.approx(500.0)
        assert agg.requests_by_provider == {"openai": 1, "anthropic": 1}
        assert agg.requests_by_agent == {"A": 1, "B": 1}


# ---------------------------------------------------------------------------
# Streaming tests
# ---------------------------------------------------------------------------

class TestStreaming:
    """Tests for the async astream() interface."""

    def test_astream_yields_chunks(self):
        router = ModelRouter(_make_settings())

        async def _run():
            chunks = []

            async def fake_astream(messages):
                for token in ["Hello", " ", "World"]:
                    yield AIMessage(content=token)

            with patch.object(router, "_build_llm") as mock_build:
                mock_llm = MagicMock()
                mock_llm.astream = fake_astream
                mock_build.return_value = mock_llm

                async for chunk in router.astream(
                    RouterRequest(messages=[HumanMessage(content="hi")], agent_name="StreamAgent")
                ):
                    chunks.append(chunk)

            return chunks

        chunks = asyncio.run(_run())
        assert "".join(chunks) == "Hello World"

    def test_astream_falls_back_on_error(self):
        router = ModelRouter(_make_settings())
        fake_response = _make_ai_response("fallback content")

        async def _run():
            chunks = []

            async def broken_astream(messages):
                raise RuntimeError("streaming not supported")
                yield  # make it a generator

            with patch.object(router, "_build_llm") as mock_build:
                mock_llm = MagicMock()
                mock_llm.astream = broken_astream
                # Also mock invoke for the sync fallback
                mock_llm.invoke.return_value = fake_response
                mock_build.return_value = mock_llm

                async for chunk in router.astream(
                    RouterRequest(messages=[HumanMessage(content="hi")], agent_name="FallbackAgent")
                ):
                    chunks.append(chunk)

            return chunks

        chunks = asyncio.run(_run())
        assert "fallback content" in "".join(chunks)


# ---------------------------------------------------------------------------
# Settings hot-swap tests
# ---------------------------------------------------------------------------

class TestSettingsHotSwap:
    """Tests for runtime configuration updates."""

    def test_update_settings_changes_strategy(self):
        router = ModelRouter(_make_settings(routing_strategy=RoutingStrategy.FIXED))
        new_settings = _make_settings(routing_strategy=RoutingStrategy.COST_OPTIMIZED)
        router.update_settings(new_settings)
        assert router.get_settings().routing_strategy == RoutingStrategy.COST_OPTIMIZED

    def test_update_settings_partial(self):
        router = ModelRouter(_make_settings())
        router.update_settings_partial(routing_strategy="latency_optimized")
        assert router.get_settings().routing_strategy == "latency_optimized"


# ---------------------------------------------------------------------------
# Provider catalog tests
# ---------------------------------------------------------------------------

class TestProviderCatalog:
    """Tests for the provider catalog and cost estimation utilities."""

    def test_estimate_cost_known_model(self):
        cost = estimate_cost("gpt-4o", prompt_tokens=1_000_000, completion_tokens=1_000_000)
        # $2.50 input + $10.00 output per 1M tokens
        assert cost == pytest.approx(12.50, abs=0.01)

    def test_estimate_cost_unknown_model_returns_zero(self):
        cost = estimate_cost("unknown-model-xyz", 1000, 1000)
        assert cost == 0.0

    def test_estimate_cost_ollama_free(self):
        cost = estimate_cost("llama3", 100_000, 100_000)
        assert cost == 0.0

    def test_provider_models_catalog_not_empty(self):
        for provider, models in PROVIDER_MODELS.items():
            assert len(models) > 0, f"Provider '{provider}' has no models"

    def test_all_catalog_models_have_valid_specs(self):
        from deepcode.router.providers import MODEL_CATALOG
        for name, spec in MODEL_CATALOG.items():
            assert spec.cost_per_1m_input >= 0, f"{name}: negative input cost"
            assert spec.cost_per_1m_output >= 0, f"{name}: negative output cost"
            assert 0.0 <= spec.quality_score <= 10.0, f"{name}: quality score out of range"
            assert spec.context_window > 0, f"{name}: zero context window"
