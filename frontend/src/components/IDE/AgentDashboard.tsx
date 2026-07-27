import React from 'react';
import {
  Cpu, ShieldAlert, Bug, Wrench, FileText, CheckCircle2, Activity,
  Zap, DollarSign, Clock, GitBranch, RefreshCw, ChevronRight,
  Database, AlertCircle,
} from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

const PROVIDER_BADGE_COLORS: Record<string, string> = {
  openai:    'bg-green-500/20 text-green-400',
  anthropic: 'bg-orange-500/20 text-orange-400',
  google:    'bg-blue-500/20 text-blue-400',
  deepseek:  'bg-purple-500/20 text-purple-400',
  groq:      'bg-yellow-500/20 text-yellow-400',
  ollama:    'bg-gray-500/20 text-gray-400',
};

const STRATEGY_LABELS: Record<string, string> = {
  fixed:             'Fixed',
  failover:          'Failover',
  cost_optimized:    'Cost-Opt',
  latency_optimized: 'Latency-Opt',
  quality_optimized: 'Quality-Opt',
  round_robin:       'Round Robin',
};

export const AgentDashboard: React.FC = () => {
  const {
    currentTaskId,
    todoItems,
    promptTokens,
    completionTokens,
    estimatedCost,
    toolLatencies,
    agentRouterMetrics,
    routerMetricsSummary,
    routingStrategy,
    selectedProvider,
    selectedModel,
  } = useIDEStore();

  const totalTokens = promptTokens + completionTokens;

  const subagents = [
    { name: 'RepoAnalyzer',   role: 'Repository indexing & AST parsing',    icon: Cpu },
    { name: 'BugFixer',       role: 'Root cause analysis & bug patching',    icon: Bug },
    { name: 'FeatureBuilder', role: 'Feature development & refactoring',     icon: Wrench },
    { name: 'SecurityAgent',  role: 'Secrets scanning & OWASP audit',        icon: ShieldAlert },
    { name: 'DocWriter',      role: 'README & API docs maintenance',         icon: FileText },
    { name: 'TestRunner',     role: 'Test execution & coverage verification', icon: CheckCircle2 },
    { name: 'CodeReviewer',   role: 'Patch review & quality gate',           icon: GitBranch },
    { name: 'GitHubAgent',    role: 'GitHub issues, PRs & release notes',    icon: Database },
  ];

  const avgLatency = routerMetricsSummary
    ? routerMetricsSummary.avg_latency_ms
    : Object.values(agentRouterMetrics).length > 0
      ? Object.values(agentRouterMetrics).reduce((s, m) => s + m.latency_ms, 0) /
        Object.values(agentRouterMetrics).length
      : 0;

  return (
    <div className="flex-1 bg-background p-4 text-xs overflow-y-auto space-y-4">

      {/* Header */}
      <div className="flex items-center justify-between border-b border-border pb-3">
        <div>
          <h2 className="text-sm font-bold text-textPrimary flex items-center space-x-2">
            <Activity className="w-4 h-4 text-accent" />
            <span>Agent Telemetry & OmniRoute Dashboard</span>
          </h2>
          <p className="text-textSecondary text-[11px]">
            Real-time tokens, cost, latency, and routing analytics
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <span className={`px-2 py-1 rounded text-[10px] font-bold bg-primary/20 text-primary`}>
            {STRATEGY_LABELS[routingStrategy] || routingStrategy}
          </span>
          <div className="text-textSecondary bg-surface px-3 py-1.5 rounded border border-border text-[11px]">
            Task: <strong className="text-primary">{currentTaskId || 'None'}</strong>
          </div>
        </div>
      </div>

      {/* ── Telemetry cards ─────────────────────────────────────────────── */}
      <div className="grid grid-cols-4 gap-3">
        <div className="bg-surface p-3 rounded-lg border border-border flex items-center space-x-3">
          <div className="p-2 bg-primary/20 rounded text-primary">
            <Zap className="w-4 h-4" />
          </div>
          <div>
            <div className="text-textSecondary text-[10px] uppercase font-bold">Total Tokens</div>
            <div className="text-sm font-bold text-white">{totalTokens.toLocaleString()}</div>
            <div className="text-[10px] text-textSecondary">
              In: {promptTokens.toLocaleString()} | Out: {completionTokens.toLocaleString()}
            </div>
          </div>
        </div>

        <div className="bg-surface p-3 rounded-lg border border-border flex items-center space-x-3">
          <div className="p-2 bg-success/20 rounded text-success">
            <DollarSign className="w-4 h-4" />
          </div>
          <div>
            <div className="text-textSecondary text-[10px] uppercase font-bold">Est API Cost</div>
            <div className="text-sm font-bold text-white">${estimatedCost.toFixed(4)}</div>
            <div className="text-[10px] text-success">
              {routerMetricsSummary
                ? `${routerMetricsSummary.total_requests} requests`
                : 'Budget: Healthy'}
            </div>
          </div>
        </div>

        <div className="bg-surface p-3 rounded-lg border border-border flex items-center space-x-3">
          <div className="p-2 bg-accent/20 rounded text-accent">
            <Clock className="w-4 h-4" />
          </div>
          <div>
            <div className="text-textSecondary text-[10px] uppercase font-bold">Avg Latency</div>
            <div className="text-sm font-bold text-white">
              {avgLatency > 0 ? `${avgLatency.toFixed(0)}ms` : '—'}
            </div>
            <div className="text-[10px] text-textSecondary">
              {routerMetricsSummary && routerMetricsSummary.total_failovers > 0
                ? `${routerMetricsSummary.total_failovers} failover(s)`
                : 'Per LLM call'}
            </div>
          </div>
        </div>

        <div className="bg-surface p-3 rounded-lg border border-border flex items-center space-x-3">
          <div className="p-2 bg-warning/20 rounded text-warning">
            <RefreshCw className="w-4 h-4" />
          </div>
          <div>
            <div className="text-textSecondary text-[10px] uppercase font-bold">Active Router</div>
            <div className="text-sm font-bold text-white truncate max-w-[80px]">{selectedModel}</div>
            <div className="text-[10px] text-warning capitalize">{selectedProvider}</div>
          </div>
        </div>
      </div>

      {/* ── Provider distribution ────────────────────────────────────────── */}
      {routerMetricsSummary && Object.keys(routerMetricsSummary.requests_by_provider).length > 0 && (
        <div className="bg-surface p-3 rounded-lg border border-border space-y-2">
          <h3 className="font-bold text-textPrimary text-xs">Provider Distribution</h3>
          <div className="flex flex-wrap gap-2">
            {Object.entries(routerMetricsSummary.requests_by_provider).map(([prov, count]) => (
              <span
                key={prov}
                className={`px-2 py-0.5 rounded text-[10px] font-bold ${PROVIDER_BADGE_COLORS[prov] || 'bg-surface text-textSecondary'}`}
              >
                {prov}: {count}
              </span>
            ))}
          </div>
          {routerMetricsSummary.success_rate < 1 && (
            <div className="flex items-center space-x-1 text-[10px] text-warning">
              <AlertCircle className="w-3 h-3" />
              <span>Success rate: {(routerMetricsSummary.success_rate * 100).toFixed(1)}%</span>
            </div>
          )}
        </div>
      )}

      {/* ── Tool call latency heatmap ────────────────────────────────────── */}
      <div className="bg-surface p-3 rounded-lg border border-border space-y-2">
        <h3 className="font-bold text-textPrimary text-xs">Tool Call Latency Heatmap</h3>
        <div className="grid grid-cols-4 gap-2">
          {Object.entries(toolLatencies).map(([tool, latency]) => (
            <div key={tool} className="bg-background p-2 rounded border border-border flex items-center justify-between">
              <span className="font-mono text-textPrimary text-[11px]">{tool}</span>
              <span className="font-bold text-accent">{latency}s</span>
            </div>
          ))}
        </div>
      </div>

      {/* ── Subagent cards with live OmniRoute metrics ───────────────────── */}
      <div className="grid grid-cols-2 gap-3">
        {subagents.map((sa) => {
          const Icon = sa.icon;
          const metrics = agentRouterMetrics[sa.name];
          return (
            <div
              key={sa.name}
              className="bg-surface p-3 rounded-lg border border-border flex flex-col space-y-2"
            >
              {/* Agent header */}
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Icon className="w-3.5 h-3.5 text-primary" />
                  <span className="font-bold text-textPrimary text-[11px]">{sa.name}</span>
                </div>
                {metrics ? (
                  <span className={`px-1.5 py-0.5 rounded text-[9px] font-semibold ${PROVIDER_BADGE_COLORS[metrics.provider] || 'bg-surface text-textSecondary'}`}>
                    {metrics.provider}
                  </span>
                ) : (
                  <span className="bg-panel text-textSecondary px-1.5 py-0.5 rounded text-[9px] font-semibold">
                    READY
                  </span>
                )}
              </div>

              {/* Role */}
              <p className="text-textSecondary text-[10px] leading-tight">{sa.role}</p>

              {/* Live metrics row */}
              {metrics ? (
                <div className="border-t border-border pt-2 space-y-1">
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-textSecondary">Model</span>
                    <span className="font-mono text-textPrimary truncate max-w-[110px]" title={metrics.model}>
                      {metrics.model}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-textSecondary">Latency</span>
                    <span className={`font-bold ${metrics.latency_ms < 600 ? 'text-success' : metrics.latency_ms < 1500 ? 'text-warning' : 'text-red-400'}`}>
                      {metrics.latency_ms.toFixed(0)}ms
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-textSecondary">Tokens</span>
                    <span className="text-accent font-bold">{metrics.total_tokens.toLocaleString()}</span>
                  </div>
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-textSecondary">Cost</span>
                    <span className="text-primary font-bold">${metrics.estimated_cost_usd.toFixed(5)}</span>
                  </div>
                </div>
              ) : (
                <div className="border-t border-border pt-2 text-[10px] text-textSecondary italic">
                  Awaiting first invocation…
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* ── Todo Execution Progress ──────────────────────────────────────── */}
      <div className="bg-surface p-3 rounded-lg border border-border">
        <h3 className="font-bold text-textPrimary mb-2">Active Task Execution Plan</h3>
        {todoItems.length === 0 ? (
          <p className="text-textSecondary italic">No active task plan running.</p>
        ) : (
          <div className="space-y-1.5">
            {todoItems.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between p-2 bg-panel rounded border border-border"
              >
                <div className="flex items-center space-x-2">
                  <span className="font-bold text-primary">#{item.id}</span>
                  <span>{item.description}</span>
                  {item.assigned_agent && agentRouterMetrics[item.assigned_agent] && (
                    <span className="text-[9px] text-textSecondary font-mono">
                      [{agentRouterMetrics[item.assigned_agent].model}]
                    </span>
                  )}
                </div>
                <span
                  className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    item.status === 'COMPLETED'   ? 'bg-success/20 text-success' :
                    item.status === 'IN_PROGRESS' ? 'bg-warning/20 text-warning animate-pulse' :
                    item.status === 'FAILED'      ? 'bg-red-500/20 text-red-400' :
                    'bg-panel text-textSecondary'
                  }`}
                >
                  {item.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
