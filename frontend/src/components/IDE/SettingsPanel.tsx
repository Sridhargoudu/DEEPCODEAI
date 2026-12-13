import React, { useState, useEffect } from 'react';
import { Eye, EyeOff, Save, CheckCircle2, AlertCircle, RefreshCw, ChevronDown, ChevronUp, Settings } from 'lucide-react';
import { useIDEStore, Provider, RoutingStrategy, AgentModelOverride, API_BASE } from '../../store/ideStore';

const PROVIDER_LABELS: Record<Provider, string> = {
  google:    'Google Gemini',
  anthropic: 'Anthropic Claude',
  openai:    'OpenAI',
  deepseek:  'DeepSeek',
  groq:      'Groq',
  ollama:    'Ollama (Local)',
};

const DEFAULT_MODEL_BY_PROVIDER: Record<Provider, string> = {
  google:    'gemini-3.8-flash',
  anthropic: 'claude-3-5-sonnet-20241022',
  openai:    'gpt-4o',
  deepseek:  'deepseek-chat',
  groq:      'llama-3.3-70b-versatile',
  ollama:    'llama3',
};

const PROVIDER_MODELS: Record<Provider, string[]> = {
  google:    ['gemini-3.8-flash', 'gemini-2.5-pro', 'gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-pro'],
  anthropic: ['claude-3-5-sonnet-20241022', 'claude-3-opus-20240229', 'claude-3-haiku-20240307'],
  openai:    ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo'],
  deepseek:  ['deepseek-chat', 'deepseek-coder', 'deepseek-reasoner'],
  groq:      ['llama-3.3-70b-versatile', 'llama-3.1-70b-versatile', 'mixtral-8x7b-32768', 'gemma2-9b-it'],
  ollama:    ['llama3', 'mistral', 'codellama', 'phi3', 'deepseek-coder-v2'],
};

const KEY_PLACEHOLDERS: Record<Exclude<Provider, 'ollama'>, string> = {
  google:    'AIza...',
  anthropic: 'sk-ant-...',
  openai:    'sk-proj-...',
  deepseek:  'sk-...',
  groq:      'gsk_...',
};

const KEY_FIELD_BY_PROVIDER: Record<Exclude<Provider, 'ollama'>, string> = {
  google:    'google_api_key',
  anthropic: 'anthropic_api_key',
  openai:    'openai_api_key',
  deepseek:  'deepseek_api_key',
  groq:      'groq_api_key',
};

const KEY_SET_FLAG_BY_PROVIDER: Record<Exclude<Provider, 'ollama'>, string> = {
  google:    'google_api_key_set',
  anthropic: 'anthropic_api_key_set',
  openai:    'openai_api_key_set',
  deepseek:  'deepseek_api_key_set',
  groq:      'groq_api_key_set',
};

const ROUTING_STRATEGIES: { value: RoutingStrategy; label: string }[] = [
  { value: 'fixed',             label: 'Direct (use selected provider only)' },
  { value: 'failover',          label: 'Failover across configured keys' },
  { value: 'cost_optimized',    label: 'Cost optimized' },
  { value: 'latency_optimized', label: 'Latency optimized' },
  { value: 'quality_optimized', label: 'Quality optimized' },
  { value: 'round_robin',       label: 'Round robin' },
];

const AGENT_NAMES = [
  'RepoAnalyzer', 'BugFixer', 'FeatureBuilder',
  'SecurityAgent', 'DocWriter', 'TestRunner',
  'CodeReviewer', 'GitHubAgent',
];

export const SettingsPanel: React.FC = () => {
  const {
    selectedProvider, setSelectedProvider,
    selectedModel, setSelectedModel,
    routingStrategy, setRoutingStrategy,
    ollamaBaseUrl, setOllamaBaseUrl,
    agentModelOverrides, replaceAgentModelOverrides,
    setGoogleApiKey, setOpenaiApiKey, setAnthropicApiKey, setDeepseekApiKey, setGroqApiKey,
  } = useIDEStore();

  const [keyInput, setKeyInput] = useState('');
  const [showKey, setShowKey] = useState(false);
  const [configuredFlags, setConfiguredFlags] = useState<Record<string, boolean>>({});
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [overrideDraft, setOverrideDraft] = useState<Record<string, AgentModelOverride>>({});
  const [saving, setSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const loadFlags = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/settings`);
      if (res.ok) {
        const data = await res.json();
        const s = data.settings || {};
        setConfiguredFlags({
          google_api_key_set: !!s.google_api_key_set,
          anthropic_api_key_set: !!s.anthropic_api_key_set,
          openai_api_key_set: !!s.openai_api_key_set,
          deepseek_api_key_set: !!s.deepseek_api_key_set,
          groq_api_key_set: !!s.groq_api_key_set,
        });
      }
    } catch {
      // Backend may be starting up
    }
  };

  useEffect(() => {
    loadFlags();
    setOverrideDraft({ ...agentModelOverrides });
  }, []);

  const handleProviderChange = (provider: Provider) => {
    setSelectedProvider(provider);
    // Auto-select the recommended model for the chosen provider
    setSelectedModel(DEFAULT_MODEL_BY_PROVIDER[provider]);
    setKeyInput('');
    setShowKey(false);
    setStatusMessage(null);
  };

  const isSelectedKeyConfigured =
    selectedProvider === 'ollama'
      ? true
      : !!configuredFlags[KEY_SET_FLAG_BY_PROVIDER[selectedProvider]];

  const handleSave = async () => {
    setSaving(true);
    setStatusMessage(null);

    try {
      const payload: Record<string, any> = {
        model_provider: selectedProvider,
        llm_model: selectedModel || DEFAULT_MODEL_BY_PROVIDER[selectedProvider],
        routing_strategy: routingStrategy,
        ollama_base_url: ollamaBaseUrl,
        agent_overrides: overrideDraft,
      };

      // Only send API key if the user actually typed a value (avoids clearing saved keys)
      const trimmedKey = keyInput.trim();
      if (selectedProvider !== 'ollama' && trimmedKey) {
        const field = KEY_FIELD_BY_PROVIDER[selectedProvider];
        payload[field] = trimmedKey;
      }

      const res = await fetch(`${API_BASE}/api/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        setStatusMessage({ type: 'error', text: `Failed to save settings (HTTP ${res.status}).` });
        return;
      }

      const data = await res.json();
      const s = data.settings || {};
      setConfiguredFlags({
        google_api_key_set: !!s.google_api_key_set,
        anthropic_api_key_set: !!s.anthropic_api_key_set,
        openai_api_key_set: !!s.openai_api_key_set,
        deepseek_api_key_set: !!s.deepseek_api_key_set,
        groq_api_key_set: !!s.groq_api_key_set,
      });

      if (selectedProvider === 'google' && trimmedKey) setGoogleApiKey(trimmedKey);
      if (selectedProvider === 'openai' && trimmedKey) setOpenaiApiKey(trimmedKey);
      if (selectedProvider === 'anthropic' && trimmedKey) setAnthropicApiKey(trimmedKey);
      if (selectedProvider === 'deepseek' && trimmedKey) setDeepseekApiKey(trimmedKey);
      if (selectedProvider === 'groq' && trimmedKey) setGroqApiKey(trimmedKey);

      replaceAgentModelOverrides(overrideDraft);
      setKeyInput('');
      setStatusMessage({
        type: 'success',
        text: `Saved. Active provider: ${PROVIDER_LABELS[selectedProvider]} (${payload.llm_model}).`,
      });
    } catch {
      setStatusMessage({ type: 'error', text: 'Unable to reach backend. Ensure the server is running.' });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="w-80 shrink-0 bg-surface border-r border-border flex flex-col h-full text-xs overflow-hidden">
      {/* Header */}
      <div className="px-5 py-4 border-b border-border">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Settings className="w-4 h-4 text-textSecondary" />
          <span>Model Settings</span>
        </h2>
        <p className="text-[11px] text-textSecondary mt-1 leading-relaxed">
          Select a provider and enter your API key. The recommended model is selected automatically.
        </p>
      </div>

      {/* Form Body */}
      <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5">
        {statusMessage && (
          <div
            className={`px-3 py-2.5 rounded-md border text-[11px] flex items-start gap-2 ${
              statusMessage.type === 'success'
                ? 'bg-background border-border text-textPrimary'
                : 'bg-background border-danger/50 text-danger'
            }`}
          >
            {statusMessage.type === 'success' ? (
              <CheckCircle2 className="w-3.5 h-3.5 mt-0.5 shrink-0 text-textPrimary" />
            ) : (
              <AlertCircle className="w-3.5 h-3.5 mt-0.5 shrink-0 text-danger" />
            )}
            <span className="leading-snug">{statusMessage.text}</span>
          </div>
        )}

        {/* 1. Provider Selection */}
        <div className="space-y-1.5">
          <label className="block text-[11px] font-medium text-textPrimary">Provider</label>
          <select
            value={selectedProvider}
            onChange={(e) => handleProviderChange(e.target.value as Provider)}
            className="w-full bg-background border border-border text-white px-3 py-2 rounded-md text-xs outline-none focus:border-textSecondary"
          >
            {(Object.keys(PROVIDER_LABELS) as Provider[]).map((p) => (
              <option key={p} value={p}>{PROVIDER_LABELS[p]}</option>
            ))}
          </select>
          <div className="flex items-center justify-between text-[11px] text-textSecondary pt-0.5">
            <span>Auto-selected model</span>
            <span className="font-mono text-textPrimary">{selectedModel}</span>
          </div>
        </div>

        {/* 2. Single API Key Input for Selected Provider */}
        {selectedProvider === 'ollama' ? (
          <div className="space-y-1.5">
            <label className="block text-[11px] font-medium text-textPrimary">Ollama Server URL</label>
            <input
              type="text"
              value={ollamaBaseUrl}
              onChange={(e) => setOllamaBaseUrl(e.target.value)}
              placeholder="http://localhost:11434"
              className="w-full bg-background border border-border text-white px-3 py-2 rounded-md text-xs font-mono outline-none focus:border-textSecondary"
            />
            <p className="text-[11px] text-textSecondary">No API key required for local Ollama.</p>
          </div>
        ) : (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label className="text-[11px] font-medium text-textPrimary">
                {PROVIDER_LABELS[selectedProvider]} API Key
              </label>
              <span className="text-[10px] font-medium text-textSecondary">
                {isSelectedKeyConfigured ? 'Saved' : 'Not set'}
              </span>
            </div>
            <div className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                value={keyInput}
                onChange={(e) => setKeyInput(e.target.value)}
                placeholder={
                  isSelectedKeyConfigured
                    ? 'Enter new key to replace saved key'
                    : KEY_PLACEHOLDERS[selectedProvider]
                }
                className="w-full bg-background border border-border text-white px-3 py-2 pr-9 rounded-md text-xs font-mono outline-none focus:border-textSecondary placeholder:text-textSecondary/60"
              />
              <button
                type="button"
                onClick={() => setShowKey((v) => !v)}
                className="absolute right-2.5 top-2.5 text-textSecondary hover:text-white"
                aria-label="Toggle API key visibility"
              >
                {showKey ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
              </button>
            </div>
            <p className="text-[11px] text-textSecondary leading-snug">
              Stored persistently on the backend. Raw keys are never sent back to the browser.
            </p>
          </div>
        )}

        {/* 3. Optional Advanced Settings (Collapsed by Default) */}
        <div className="pt-2 border-t border-border">
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className="w-full flex items-center justify-between text-[11px] font-medium text-textSecondary hover:text-white py-1"
          >
            <span>Advanced Options</span>
            {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>

          {showAdvanced && (
            <div className="pt-3 space-y-4">
              <div className="space-y-1.5">
                <label className="block text-[11px] font-medium text-textPrimary">Model Override</label>
                <select
                  value={selectedModel}
                  onChange={(e) => setSelectedModel(e.target.value)}
                  className="w-full bg-background border border-border text-white px-3 py-2 rounded-md text-xs font-mono outline-none focus:border-textSecondary"
                >
                  {(PROVIDER_MODELS[selectedProvider] || []).map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="block text-[11px] font-medium text-textPrimary">Routing Mode</label>
                <select
                  value={routingStrategy}
                  onChange={(e) => setRoutingStrategy(e.target.value as RoutingStrategy)}
                  className="w-full bg-background border border-border text-white px-3 py-2 rounded-md text-xs outline-none focus:border-textSecondary"
                >
                  {ROUTING_STRATEGIES.map((s) => (
                    <option key={s.value} value={s.value}>{s.label}</option>
                  ))}
                </select>
              </div>

              <div className="space-y-2">
                <label className="block text-[11px] font-medium text-textPrimary">Per-Agent Overrides</label>
                {AGENT_NAMES.map((agentName) => {
                  const ov = overrideDraft[agentName];
                  return (
                    <div key={agentName} className="bg-background border border-border rounded-md p-2 space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-medium text-textPrimary">{agentName}</span>
                        {ov && (
                          <button
                            type="button"
                            onClick={() => {
                              const next = { ...overrideDraft };
                              delete next[agentName];
                              setOverrideDraft(next);
                            }}
                            className="text-[10px] text-textSecondary hover:text-white"
                          >
                            Clear
                          </button>
                        )}
                      </div>
                      <div className="grid grid-cols-2 gap-1.5">
                        <select
                          value={ov?.provider || ''}
                          onChange={(e) => {
                            const p = e.target.value as Provider;
                            if (!p) {
                              const next = { ...overrideDraft };
                              delete next[agentName];
                              setOverrideDraft(next);
                            } else {
                              setOverrideDraft((d) => ({
                                ...d,
                                [agentName]: { provider: p, model: DEFAULT_MODEL_BY_PROVIDER[p] },
                              }));
                            }
                          }}
                          className="bg-surface border border-border text-textPrimary p-1 rounded text-[10px] outline-none"
                        >
                          <option value="">Default</option>
                          {(Object.keys(PROVIDER_LABELS) as Provider[]).map((p) => (
                            <option key={p} value={p}>{PROVIDER_LABELS[p]}</option>
                          ))}
                        </select>
                        <select
                          value={ov?.model || ''}
                          disabled={!ov?.provider}
                          onChange={(e) =>
                            setOverrideDraft((d) => ({
                              ...d,
                              [agentName]: { ...d[agentName], model: e.target.value },
                            }))
                          }
                          className="bg-surface border border-border text-textPrimary p-1 rounded text-[10px] outline-none disabled:opacity-40"
                        >
                          {ov?.provider
                            ? PROVIDER_MODELS[ov.provider].map((m) => (
                                <option key={m} value={m}>{m}</option>
                              ))
                            : <option value="">—</option>}
                        </select>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Save Action */}
      <div className="px-5 py-4 border-t border-border">
        <button
          onClick={handleSave}
          disabled={saving}
          className="w-full flex items-center justify-center gap-2 bg-primary hover:bg-primary/90 disabled:opacity-50 text-white font-semibold py-2 px-3 rounded-md text-xs transition-colors"
        >
          {saving ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
          <span>{saving ? 'Saving...' : 'Save Settings'}</span>
        </button>
      </div>
    </div>
  );
};
