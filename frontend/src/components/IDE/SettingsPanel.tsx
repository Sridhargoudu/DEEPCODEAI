import React, { useState, useEffect } from 'react';
import {
  Key, Eye, EyeOff, Save, CheckCircle2, Cpu, Globe, Zap, DollarSign,
  BarChart2, RefreshCw, Settings, AlertCircle, ChevronDown, ChevronUp,
} from 'lucide-react';
import { useIDEStore, Provider, RoutingStrategy, AgentModelOverride } from '../../store/ideStore';

// â”€â”€ Provider metadata â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

const PROVIDER_LABELS: Record<Provider, string> = {
  openai:    'OpenAI',
  anthropic: 'Anthropic Claude',
  google:    'Google Gemini',
  deepseek:  'DeepSeek',
  groq:      'Groq (Ultra-Fast)',
  ollama:    'Ollama (Local)',
};

const PROVIDER_MODELS: Record<Provider, string[]> = {
  openai:    ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo'],
  anthropic: ['claude-3-5-sonnet-20241022', 'claude-3-opus-20240229', 'claude-3-haiku-20240307'],
  google:    ['gemini-2.0-flash', 'gemini-1.5-pro', 'gemini-1.5-flash'],
  deepseek:  ['deepseek-chat', 'deepseek-coder', 'deepseek-reasoner'],
  groq:      ['llama-3.3-70b-versatile', 'llama-3.1-70b-versatile', 'mixtral-8x7b-32768', 'gemma2-9b-it'],
  ollama:    ['llama3', 'mistral', 'codellama', 'phi3', 'deepseek-coder-v2'],
};

const ROUTING_STRATEGIES: { value: RoutingStrategy; label: string; description: string }[] = [
  { value: 'fixed',             label: 'Fixed',             description: 'Always use the selected default provider and model.' },
  { value: 'failover',          label: 'Failover',          description: 'Use default provider; auto-fail-over to next on errors.' },
  { value: 'cost_optimized',    label: 'Cost Optimised',    description: 'Automatically select the cheapest available provider.' },
  { value: 'latency_optimized', label: 'Latency Optimised', description: 'Select the provider with lowest estimated response time.' },
  { value: 'quality_optimized', label: 'Quality Optimised', description: 'Pick the highest-quality model across all providers.' },
  { value: 'round_robin',       label: 'Round Robin',       description: 'Cycle requests across all configured providers evenly.' },
];

const AGENT_NAMES = [
  'RepoAnalyzer', 'BugFixer', 'FeatureBuilder',
  'SecurityAgent', 'DocWriter', 'TestRunner',
  'CodeReviewer', 'GitHubAgent',
];

// â”€â”€ Helper components â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

const SectionHeader: React.FC<{ icon: React.ReactNode; title: string; subtitle?: string }> = ({ icon, title, subtitle }) => (
  <div className="border-b border-border pb-2">
    <h3 className="text-xs font-bold text-textPrimary flex items-center space-x-1.5">
      {icon}
      <span>{title}</span>
    </h3>
    {subtitle && <p className="text-[10px] text-textSecondary mt-0.5">{subtitle}</p>}
  </div>
);

const ApiKeyField: React.FC<{
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  isSet?: boolean;
}> = ({ label, value, onChange, placeholder = 'â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢', isSet }) => {
  const [show, setShow] = useState(false);
  return (
    <div className="space-y-1">
      <label className="flex items-center justify-between text-[11px] font-semibold text-textPrimary">
        <span>{label}</span>
        {isSet && <span className="text-[10px] text-success font-medium">Configured</span>}
      </label>
      <div className="relative">
        <input
          type={show ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="w-full bg-background border border-border text-textPrimary p-1.5 pr-8 rounded text-[11px] font-mono outline-none focus:border-primary"
        />
        <button
          type="button"
          onClick={() => setShow((s) => !s)}
          className="absolute right-2 top-2 text-textSecondary hover:text-white"
          aria-label="Toggle visibility"
        >
          {show ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
        </button>
      </div>
    </div>
  );
};

// â”€â”€ Main component â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

export const SettingsPanel: React.FC = () => {
  const {
    selectedProvider, setSelectedProvider,
    selectedModel, setSelectedModel,
    routingStrategy, setRoutingStrategy,
    omniRouteApiKey, setOmniRouteApiKey,
    openaiApiKey, setOpenaiApiKey,
    anthropicApiKey, setAnthropicApiKey,
    googleApiKey, setGoogleApiKey,
    deepseekApiKey, setDeepseekApiKey,
    groqApiKey, setGroqApiKey,
    ollamaBaseUrl, setOllamaBaseUrl,
    agentModelOverrides, setAgentModelOverride,
    routerMetricsSummary,
  } = useIDEStore();

  const [saving, setSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [showOverrides, setShowOverrides] = useState(false);
  const [overrideDraft, setOverrideDraft] = useState<Record<string, AgentModelOverride>>({});

  // Seed draft from store on mount
  useEffect(() => {
    setOverrideDraft({ ...agentModelOverrides });
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setSaveError(null);
    try {
      // 1. Save general settings + API keys
      const settingsRes = await fetch('http://localhost:8000/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model_provider: selectedProvider,
          llm_model: selectedModel,
          routing_strategy: routingStrategy,
          omniroute_api_key: omniRouteApiKey,
          openai_api_key: openaiApiKey,
          anthropic_api_key: anthropicApiKey,
          google_api_key: googleApiKey,
          deepseek_api_key: deepseekApiKey,
          groq_api_key: groqApiKey,
          ollama_base_url: ollamaBaseUrl,
          agent_overrides: overrideDraft,
        }),
      });

      // 2. Push routing strategy + overrides to the ModelRouter directly
      await fetch('http://localhost:8000/api/router/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          routing_strategy: routingStrategy,
          default_provider: selectedProvider,
          default_model: selectedModel,
          agent_overrides: overrideDraft,
        }),
      });

      if (settingsRes.ok) {
        // Persist overrides to store
        Object.entries(overrideDraft).forEach(([agent, ov]) => {
          setAgentModelOverride(agent, ov);
        });
        setSavedSuccess(true);
        setTimeout(() => setSavedSuccess(false), 3000);
      } else {
        setSaveError('Failed to save. Check API connectivity.');
      }
    } catch (e) {
      setSaveError('Network error â€“ is the backend running?');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="w-80 bg-surface border-r border-border flex flex-col h-full text-xs overflow-y-auto">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <h2 className="text-sm font-bold text-textPrimary flex items-center space-x-2">
          <Settings className="w-4 h-4 text-accent" />
          <span>OmniRoute AI Settings</span>
        </h2>
        <p className="text-textSecondary text-[10px] mt-1">
          Configure providers, routing strategy, API keys, and per-agent model overrides.
        </p>
      </div>

      <div className="p-4 space-y-5 flex-1">

        {/* Status banners */}
        {savedSuccess && (
          <div className="bg-success/15 text-success border border-success/30 p-2 rounded flex items-center space-x-2">
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
            <span className="font-semibold text-[11px]">Settings saved & ModelRouter updated!</span>
          </div>
        )}
        {saveError && (
          <div className="bg-red-500/15 text-red-400 border border-red-500/30 p-2 rounded flex items-center space-x-2">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span className="text-[11px]">{saveError}</span>
          </div>
        )}

        {/* â”€â”€ 1. Routing Strategy â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */}
        <div className="space-y-2">
          <SectionHeader
            icon={<RefreshCw className="w-3 h-3 text-accent" />}
            title="Routing Strategy"
            subtitle="How OmniRoute selects a provider for each request"
          />
          <div className="space-y-1">
            {ROUTING_STRATEGIES.map((s) => (
              <label
                key={s.value}
                className={`flex items-start space-x-2 p-2 rounded cursor-pointer border ${
                  routingStrategy === s.value
                    ? 'border-primary bg-primary/10'
                    : 'border-border hover:border-border/80 hover:bg-panel'
                }`}
              >
                <input
                  type="radio"
                  name="routing_strategy"
                  value={s.value}
                  checked={routingStrategy === s.value}
                  onChange={() => setRoutingStrategy(s.value)}
                  className="mt-0.5 accent-primary"
                />
                <div>
                  <div className="font-semibold text-textPrimary text-[11px]">{s.label}</div>
                  <div className="text-[10px] text-textSecondary leading-snug">{s.description}</div>
                </div>
              </label>
            ))}
          </div>
        </div>

        {/* â”€â”€ 2. Default Provider & Model â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */}
        <div className="space-y-2">
          <SectionHeader
            icon={<Cpu className="w-3 h-3 text-primary" />}
            title="Default Provider & Model"
            subtitle="Used when strategy is Fixed or as the primary in Failover"
          />
          <div className="space-y-1.5">
            <label className="text-[11px] font-semibold text-textPrimary">Provider</label>
            <select
              value={selectedProvider}
              onChange={(e) => {
                const p = e.target.value as Provider;
                setSelectedProvider(p);
                setSelectedModel(PROVIDER_MODELS[p][0]);
              }}
              className="w-full bg-background border border-border text-textPrimary p-1.5 rounded text-[11px] outline-none focus:border-primary"
            >
              {(Object.keys(PROVIDER_LABELS) as Provider[]).map((p) => (
                <option key={p} value={p}>{PROVIDER_LABELS[p]}</option>
              ))}
            </select>

            <label className="text-[11px] font-semibold text-textPrimary">Model</label>
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="w-full bg-background border border-border text-textPrimary p-1.5 rounded text-[11px] outline-none focus:border-primary"
            >
              {(PROVIDER_MODELS[selectedProvider] || []).map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>
        </div>

        {/* â”€â”€ 3. API Keys â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */}
        <div className="space-y-3">
          <SectionHeader
            icon={<Key className="w-3 h-3 text-warning" />}
            title="API Keys"
            subtitle="Keys are stored in the backend session only"
          />
          <div className="p-2 rounded border border-accent/40 bg-accent/5 space-y-1.5">
            <p className="text-[10px] text-accent font-semibold">OmniRoute Universal Key</p>
            <ApiKeyField
              label="OmniRoute API Key"
              value={omniRouteApiKey}
              onChange={setOmniRouteApiKey}
              placeholder="or-..."
              isSet={!!omniRouteApiKey}
            />
            <p className="text-[10px] text-textSecondary leading-snug">
              When set, this key is used as the fallback for all providers that don't have their own key configured.
            </p>
          </div>
          <ApiKeyField label="OpenAI API Key"    value={openaiApiKey}    onChange={setOpenaiApiKey}    placeholder="sk-proj-..."   isSet={!!openaiApiKey} />
          <ApiKeyField label="Anthropic API Key" value={anthropicApiKey} onChange={setAnthropicApiKey} placeholder="sk-ant-..."    isSet={!!anthropicApiKey} />
          <ApiKeyField label="Google API Key"    value={googleApiKey}    onChange={setGoogleApiKey}    placeholder="AIza..."       isSet={!!googleApiKey} />
          <ApiKeyField label="DeepSeek API Key"  value={deepseekApiKey}  onChange={setDeepseekApiKey}  placeholder="sk-..."        isSet={!!deepseekApiKey} />
          <ApiKeyField label="Groq API Key"      value={groqApiKey}      onChange={setGroqApiKey}      placeholder="gsk_..."       isSet={!!groqApiKey} />

          <div className="space-y-1">
            <label className="text-[11px] font-semibold text-textPrimary">Ollama Base URL</label>
            <input
              type="text"
              value={ollamaBaseUrl}
              onChange={(e) => setOllamaBaseUrl(e.target.value)}
              className="w-full bg-background border border-border text-textPrimary p-1.5 rounded text-[11px] font-mono outline-none focus:border-primary"
              placeholder="http://localhost:11434"
            />
          </div>
        </div>

        {/* â”€â”€ 4. Per-agent model overrides â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */}
        <div className="space-y-2">
          <button
            type="button"
            onClick={() => setShowOverrides((v) => !v)}
            className="w-full flex items-center justify-between text-[11px] font-bold text-textPrimary border-b border-border pb-2"
          >
            <span className="flex items-center space-x-1.5">
              <Globe className="w-3 h-3 text-accent" />
              <span>Per-Agent Model Overrides</span>
            </span>
            {showOverrides ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>

          {showOverrides && (
            <div className="space-y-2 pt-1">
              <p className="text-[10px] text-textSecondary">
                Override the model for a specific subagent. Leave provider empty to use global routing.
              </p>
              {AGENT_NAMES.map((agentName) => {
                const ov = overrideDraft[agentName];
                return (
                  <div key={agentName} className="bg-background rounded border border-border p-2 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-textPrimary text-[11px]">{agentName}</span>
                      {ov && (
                        <button
                          type="button"
                          onClick={() => {
                            const next = { ...overrideDraft };
                            delete next[agentName];
                            setOverrideDraft(next);
                          }}
                          className="text-[10px] text-red-400 hover:text-red-300"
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
                              [agentName]: { provider: p, model: PROVIDER_MODELS[p][0] },
                            }));
                          }
                        }}
                        className="bg-surface border border-border text-textPrimary p-1 rounded text-[10px] outline-none focus:border-primary"
                      >
                        <option value="">â€” use global â€”</option>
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
                        className="bg-surface border border-border text-textPrimary p-1 rounded text-[10px] outline-none focus:border-primary disabled:opacity-40"
                      >
                        {ov?.provider
                          ? PROVIDER_MODELS[ov.provider].map((m) => (
                              <option key={m} value={m}>{m}</option>
                            ))
                          : <option value="">â€”</option>}
                      </select>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* â”€â”€ 5. Live router stats â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */}
        {routerMetricsSummary && (
          <div className="space-y-2">
            <SectionHeader
              icon={<BarChart2 className="w-3 h-3 text-accent" />}
              title="Live Router Stats"
            />
            <div className="grid grid-cols-2 gap-2">
              {[
                { label: 'Requests', value: routerMetricsSummary.total_requests },
                { label: 'Tokens', value: routerMetricsSummary.total_tokens.toLocaleString() },
                { label: 'Avg Latency', value: `${routerMetricsSummary.avg_latency_ms.toFixed(0)}ms` },
                { label: 'Est. Cost', value: `$${routerMetricsSummary.total_estimated_cost_usd.toFixed(4)}` },
              ].map((s) => (
                <div key={s.label} className="bg-background p-2 rounded border border-border">
                  <div className="text-[10px] text-textSecondary">{s.label}</div>
                  <div className="font-bold text-textPrimary text-xs">{s.value}</div>
                </div>
              ))}
            </div>
            {Object.keys(routerMetricsSummary.requests_by_provider).length > 0 && (
              <div className="bg-background p-2 rounded border border-border space-y-1">
                <div className="text-[10px] text-textSecondary font-semibold uppercase">Provider usage</div>
                {Object.entries(routerMetricsSummary.requests_by_provider).map(([prov, count]) => (
                  <div key={prov} className="flex justify-between text-[10px]">
                    <span className="text-textPrimary">{PROVIDER_LABELS[prov as Provider] || prov}</span>
                    <span className="font-bold text-accent">{count}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Sticky Save Button */}
      <div className="p-4 border-t border-border">
        <button
          onClick={handleSave}
          disabled={saving}
          className="w-full flex items-center justify-center space-x-2 bg-primary hover:bg-primary/80 disabled:opacity-50 text-white font-bold py-2 px-3 rounded text-xs transition-colors"
        >
          {saving ? (
            <RefreshCw className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Save className="w-3.5 h-3.5" />
          )}
          <span>{saving ? 'Savingâ€¦' : 'Save & Apply Settings'}</span>
        </button>
      </div>
    </div>
  );
};
