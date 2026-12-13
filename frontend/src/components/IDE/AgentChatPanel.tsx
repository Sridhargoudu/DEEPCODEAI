import React, { useState, useEffect, useRef } from 'react';
import {
  Bot, Sparkles, CornerDownLeft, Copy, Check, Trash2,
  Wrench, ChevronDown, ChevronUp, CheckCircle2, XCircle, History, X,
} from 'lucide-react';
import { useIDEStore, API_BASE, WS_URL, AgentLog } from '../../store/ideStore';

/** Lightweight formatter turning Markdown output into clean, readable JSX (zero raw pipe clutter). */
const FormattedMessage: React.FC<{ text: string }> = ({ text }) => {
  const blocks = text.split(/(```[\s\S]*?```)/g);

  const renderInline = (line: string) => {
    const parts = line.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} className="font-semibold text-white">{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code key={i} className="bg-background border border-border/70 px-1 py-0.5 rounded font-mono text-[10px] text-accent">
            {part.slice(1, -1)}
          </code>
        );
      }
      return <React.Fragment key={i}>{part}</React.Fragment>;
    });
  };

  return (
    <div className="space-y-1.5 text-[11px] leading-relaxed text-textPrimary select-text cursor-text break-words">
      {blocks.map((block, bIdx) => {
        if (block.startsWith('```') && block.endsWith('```')) {
          const inner = block.slice(3, -3);
          const firstNewline = inner.indexOf('\n');
          const lang = firstNewline >= 0 ? inner.slice(0, firstNewline).trim() : '';
          const code = firstNewline >= 0 ? inner.slice(firstNewline + 1) : inner;
          return (
            <div key={bIdx} className="bg-background border border-border rounded-md overflow-hidden my-1.5">
              {lang && (
                <div className="px-2 py-0.5 text-[9px] uppercase font-mono text-textSecondary border-b border-border bg-panel/50">
                  {lang}
                </div>
              )}
              <pre className="p-2 overflow-x-auto font-mono text-[10px] text-textPrimary whitespace-pre">
                {code.trimEnd()}
              </pre>
            </div>
          );
        }

        const lines = block.split('\n');
        return (
          <div key={bIdx} className="space-y-1">
            {lines.map((rawLine, lIdx) => {
              const line = rawLine.trimEnd();
              if (!line.trim()) return null;
              if (/^#{1,4}\s+/.test(line)) {
                const headingText = line.replace(/^#{1,4}\s+/, '');
                return (
                  <div key={lIdx} className="font-semibold text-white text-[11px] pt-1">
                    {renderInline(headingText)}
                  </div>
                );
              }
              if (/^[-*]\s+/.test(line.trim())) {
                return (
                  <div key={lIdx} className="flex items-start gap-1.5 pl-1">
                    <span className="text-textSecondary mt-0.5">•</span>
                    <span>{renderInline(line.trim().slice(2))}</span>
                  </div>
                );
              }
              if (/^\d+\.\s+/.test(line.trim())) {
                return (
                  <div key={lIdx} className="pl-1">
                    {renderInline(line.trim())}
                  </div>
                );
              }
              if (/^\|[\s-:|]+\|$/.test(line.trim())) {
                return null;
              }
              if (line.trim().startsWith('|') && line.trim().endsWith('|')) {
                const cells = line.trim().slice(1, -1).split('|').map((c) => c.trim());
                return (
                  <div key={lIdx} className="bg-background/60 border border-border/60 rounded px-2 py-1 text-[10px] font-mono">
                    {cells.filter(Boolean).join(' · ')}
                  </div>
                );
              }
              return <p key={lIdx}>{renderInline(line)}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
};

const ToolOutputChips: React.FC<{ toolResults: { tool: string; output: string }[] }> = ({ toolResults }) => {
  const [openIdx, setOpenIdx] = useState<number | null>(null);
  if (!toolResults || toolResults.length === 0) return null;

  return (
    <div className="mt-2 pt-2 border-t border-border/60 space-y-1.5">
      <div className="text-[9px] uppercase tracking-wider font-semibold text-textSecondary flex items-center gap-1">
        <Wrench className="w-2.5 h-2.5" />
        <span>Tools Used ({toolResults.length})</span>
      </div>
      <div className="flex flex-wrap gap-1">
        {toolResults.map((tr, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => setOpenIdx(openIdx === idx ? null : idx)}
            className={`px-1.5 py-0.5 rounded border text-[10px] font-mono flex items-center gap-1 transition ${
              openIdx === idx
                ? 'bg-primary/20 border-primary/50 text-white'
                : 'bg-background border-border text-textSecondary hover:text-white'
            }`}
          >
            <span>{tr.tool}</span>
            {openIdx === idx ? <ChevronUp className="w-2.5 h-2.5" /> : <ChevronDown className="w-2.5 h-2.5" />}
          </button>
        ))}
      </div>
      {openIdx !== null && toolResults[openIdx] && (
        <pre className="p-2 bg-background border border-border rounded text-[10px] font-mono text-textSecondary whitespace-pre-wrap break-words max-h-40 overflow-y-auto select-text">
          {toolResults[openIdx].output}
        </pre>
      )}
    </div>
  );
};

export const AgentChatPanel: React.FC = () => {
  const {
    agentLogs,
    appendAgentLog,
    currentTaskId,
    setCurrentTaskId,
    todoItems,
    setTodoItems,
    selectedProvider,
    selectedModel,
    skills,
    fetchSkills,
    recordRouterMetric,
    updateRouterMetricsSummary,
    setPendingApproval,
    setAgentStatus,
    resetAgentStatuses,
  } = useIDEStore();

  const [prompt, setPrompt] = useState('');
  const [running, setRunning] = useState(false);
  const [mode, setMode] = useState<'auto' | 'chat' | 'agent'>('auto');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [showHistory, setShowHistory] = useState(false);
  const [taskHistory, setTaskHistory] = useState<any[]>([]);
  const wsRef = useRef<WebSocket | null>(null);

  const loadTaskHistory = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/agents/tasks`);
      if (res.ok) {
        const data = await res.json();
        setTaskHistory(data.tasks || []);
      }
    } catch {
      // ignore
    }
  };
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const logEndRef = useRef<HTMLDivElement | null>(null);

  const shouldUseAgentSwarm = (text: string, skillId?: string): boolean => {
    if (skillId) return true;
    if (mode === 'agent') return true;
    if (mode === 'chat') return false;
    const lower = text.trim().toLowerCase();
    if (lower.startsWith('/')) return true;
    const actionKeywords = [
      'fix ', 'bug', 'error', 'traceback', 'implement', 'build ', 'create ',
      'refactor', 'run test', 'pytest', 'security', 'audit', 'scan ',
      'code review', 'review my', 'update doc', 'changelog', 'release',
      'pull request', 'dependency', 'dependencies', 'analyze repo', 'scan repo',
    ];
    return actionKeywords.some((kw) => lower.includes(kw));
  };

  const handleCopyMessage = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    setCopiedId(id);
    setTimeout(() => setCopiedId((prev) => (prev === id ? null : prev)), 1500);
  };

  useEffect(() => {
    if (skills.length === 0) fetchSkills();
  }, [skills.length, fetchSkills]);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [agentLogs.length]);

  useEffect(() => {
    let unmounted = false;

    const connect = () => {
      if (unmounted) return;
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          const { type, payload } = msg;

          if (type === 'router:metric') {
            recordRouterMetric(payload);
          } else if (type === 'router:metrics_summary') {
            updateRouterMetricsSummary(payload);
          } else if (type === 'task:created') {
            if (payload?.task_id) setCurrentTaskId(payload.task_id);
            if (payload?.todo) setTodoItems(payload.todo);
            resetAgentStatuses();
            setRunning(true);
          } else if (type === 'todo:updated') {
            if (payload?.todo) setTodoItems(payload.todo);
          } else if (type === 'agent:started') {
            if (payload?.agent) setAgentStatus(payload.agent, 'RUNNING');
          } else if (type === 'agent:completed') {
            if (payload?.agent) {
              setAgentStatus(payload.agent, payload.status === 'FAILED' ? 'FAILED' : 'COMPLETED');
            }
            if (payload?.content || (payload?.tool_results && payload.tool_results.length > 0)) {
              const latencyMs = payload?.metrics?.latency_ms;
              appendAgentLog({
                id: `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
                timestamp: new Date().toLocaleTimeString(),
                agent: payload?.agent || 'Subagent',
                message: payload?.content || 'Step completed.',
                type: payload?.status === 'FAILED' ? 'error' : 'success',
                status: payload?.status,
                stepId: payload?.step_id,
                model: payload?.metrics?.model,
                latencyMs: typeof latencyMs === 'number' ? Math.round(latencyMs) : undefined,
                toolResults: payload?.tool_results || [],
              });
            }
          } else if (type === 'agent:log') {
            appendAgentLog({
              id: `${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
              timestamp: new Date().toLocaleTimeString(),
              agent: payload?.agent || 'PlannerOrchestrator',
              message: payload?.message || '',
              type: 'info',
            });
          } else if (type === 'approval:requested') {
            setPendingApproval(payload);
            appendAgentLog({
              id: `${Date.now()}_appr`,
              timestamp: new Date().toLocaleTimeString(),
              agent: 'HITL Gate',
              message: `Approval requested for \`${payload?.action_type}\`: ${payload?.description}`,
              type: 'warning',
            });
          } else if (type === 'approval:resolved') {
            setPendingApproval(null);
            appendAgentLog({
              id: `${Date.now()}_appr_res`,
              timestamp: new Date().toLocaleTimeString(),
              agent: 'HITL Gate',
              message: `Approval \`${payload?.approval_id}\` resolved: **${payload?.decision}**`,
              type: payload?.decision === 'APPROVED' ? 'success' : 'warning',
            });
          } else if (type === 'workspace:file_changed') {
            appendAgentLog({
              id: `${Date.now()}_fs`,
              timestamp: new Date().toLocaleTimeString(),
              agent: payload?.agent || 'Workspace',
              message: `Workspace updated via ${(payload?.tools || []).join(', ')}. Refreshing Explorer...`,
              type: 'info',
            });
            window.dispatchEvent(new CustomEvent('deepcode:workspace-changed'));
          } else if (type === 'task:completed') {
            if (payload?.router_metrics) updateRouterMetricsSummary(payload.router_metrics);
            if (payload?.result?.todo_list) setTodoItems(payload.result.todo_list);
            const summary = payload?.result?.final_summary || `Task \`${payload?.task_id}\` completed in ${payload?.elapsed ?? 0}s.`;
            appendAgentLog({
              id: `${Date.now()}_done`,
              timestamp: new Date().toLocaleTimeString(),
              agent: 'Summary',
              message: `${summary}\n\nElapsed: \`${payload?.elapsed ?? 0}s\``,
              type: 'success',
              status: 'COMPLETED',
            });
            setRunning(false);
          } else if (type === 'task:failed') {
            appendAgentLog({
              id: `${Date.now()}_err`,
              timestamp: new Date().toLocaleTimeString(),
              agent: 'System',
              message: `Task \`${payload?.task_id}\` failed: ${payload?.error}`,
              type: 'error',
              status: 'FAILED',
            });
            setRunning(false);
          }
        } catch {
          // Ignore malformed WS payloads
        }
      };

      ws.onclose = () => {
        if (!unmounted) reconnectTimerRef.current = setTimeout(connect, 3000);
      };
    };

    connect();
    return () => {
      unmounted = true;
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      wsRef.current?.close();
    };
  }, []);

  const handleLaunchTask = async (customPrompt?: string, skillId?: string) => {
    const text = (customPrompt || prompt).trim();
    if (!text) return;

    const useSwarm = shouldUseAgentSwarm(text, skillId);
    setPrompt('');
    setRunning(true);

    appendAgentLog({
      id: Date.now().toString(),
      timestamp: new Date().toLocaleTimeString(),
      agent: 'User',
      message: text,
      type: 'info',
    });

    if (!useSwarm) {
      const streamId = `${Date.now()}_chat`;
      try {
        const history = agentLogs
          .filter((l) => l.agent === 'User' || l.agent === 'DeepCode AI')
          .slice(-8)
          .map((l) => ({
            role: l.agent === 'User' ? 'user' : 'assistant',
            content: l.message,
          }));

        appendAgentLog({
          id: streamId,
          timestamp: new Date().toLocaleTimeString(),
          agent: 'DeepCode AI',
          message: '',
          type: 'success',
        });

        const res = await fetch(`${API_BASE}/api/agents/chat/stream`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: text,
            history,
            provider: selectedProvider,
            model_name: selectedModel,
          }),
        });

        if (!res.ok || !res.body) {
          throw new Error(`HTTP ${res.status}`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let accumulated = '';
        let modelUsed = selectedModel;
        let latencyMs: number | undefined;

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n\n');
          buffer = lines.pop() || '';
          for (const block of lines) {
            const dataLine = block.split('\n').find((l) => l.startsWith('data: '));
            if (!dataLine) continue;
            const evt = JSON.parse(dataLine.slice(6));
            if (evt.type === 'meta') {
              modelUsed = evt.model || modelUsed;
            } else if (evt.type === 'token') {
              accumulated += evt.text;
              useIDEStore.setState((state) => ({
                agentLogs: state.agentLogs.map((l) =>
                  l.id === streamId ? { ...l, message: accumulated, model: modelUsed } : l
                ),
              }));
            } else if (evt.type === 'done') {
              latencyMs = typeof evt.latency_ms === 'number' ? Math.round(evt.latency_ms) : undefined;
              useIDEStore.setState((state) => ({
                agentLogs: state.agentLogs.map((l) =>
                  l.id === streamId ? { ...l, message: accumulated || 'Done.', latencyMs, model: modelUsed } : l
                ),
              }));
            } else if (evt.type === 'error') {
              const rawErr = String(evt.error || 'Unknown error');
              const friendly =
                rawErr.includes('RESOURCE_EXHAUSTED') || rawErr.includes('429')
                  ? '**Rate/Quota limit reached.** Open **Settings → Advanced Options → Model Override** to switch models (e.g. `gemini-2.5-flash`) or add another provider key.'
                  : `Chat error: ${rawErr}`;
              useIDEStore.setState((state) => ({
                agentLogs: state.agentLogs.map((l) =>
                  l.id === streamId ? { ...l, agent: 'System', message: friendly, type: 'error', status: 'FAILED' } : l
                ),
              }));
            }
          }
        }
      } catch (e: any) {
        useIDEStore.setState((state) => ({
          agentLogs: state.agentLogs.map((l) =>
            l.id === streamId
              ? { ...l, agent: 'System', message: `Connection Error: ${e.message}`, type: 'error', status: 'FAILED' }
              : l
          ),
        }));
      } finally {
        setRunning(false);
      }
      return;
    }

    resetAgentStatuses();
    try {
      const res = await fetch(`${API_BASE}/api/agents/task`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_request: text,
          skill_id: skillId,
          provider: selectedProvider,
          model_name: selectedModel,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        setCurrentTaskId(data.task_id);
        if (data.todo) setTodoItems(data.todo);
      } else {
        appendAgentLog({
          id: (Date.now() + 1).toString(),
          timestamp: new Date().toLocaleTimeString(),
          agent: 'System',
          message: `Error launching task: HTTP ${res.status}`,
          type: 'error',
          status: 'FAILED',
        });
        setRunning(false);
      }
    } catch (e: any) {
      appendAgentLog({
        id: (Date.now() + 1).toString(),
        timestamp: new Date().toLocaleTimeString(),
        agent: 'System',
        message: `Connection Error: ${e.message}`,
        type: 'error',
        status: 'FAILED',
      });
      setRunning(false);
    }
  };

  const quickActions =
    skills.length > 0
      ? skills.map((s) => ({ label: s.command, text: s.default_prompt, skillId: s.id }))
      : [
          { label: '/analyze', text: 'Scan current repository structure and provide architectural summary.', skillId: 'repository_analysis' },
          { label: '/fix', text: 'Identify and fix failing pytest tests or errors in workspace.', skillId: 'bug_fix' },
          { label: '/security', text: 'Audit codebase for secrets, vulnerabilities, and unsafe patterns.', skillId: 'security_review' },
          { label: '/test', text: 'Run full project unit test suite and generate coverage report.', skillId: 'testing' },
        ];

  const renderLogCard = (log: AgentLog) => {
    const isUser = log.agent === 'User';
    const isError = log.type === 'error' || log.status === 'FAILED';
    const isSuccessCard = log.status === 'COMPLETED' || log.status === 'SUCCESS';

    return (
      <div
        key={log.id}
        className={`p-3 rounded-lg border ${
          isUser
            ? 'bg-primary/10 border-primary/30 ml-6'
            : isError
            ? 'bg-background border-danger/40'
            : 'bg-background/90 border-border'
        }`}
      >
        <div className="flex items-center justify-between gap-2 mb-1.5 text-[10px]">
          <div className="flex items-center gap-1.5 min-w-0">
            <Bot className="w-3 h-3 text-textSecondary shrink-0" />
            <span className="font-semibold text-white truncate">
              {log.agent}
              {log.stepId ? ` #${log.stepId}` : ''}
            </span>
            {isSuccessCard && <CheckCircle2 className="w-3 h-3 text-emerald-400 shrink-0" />}
            {isError && <XCircle className="w-3 h-3 text-red-400 shrink-0" />}
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            {log.latencyMs !== undefined && (
              <span className="text-[9px] font-mono text-textSecondary">{(log.latencyMs / 1000).toFixed(1)}s</span>
            )}
            <span className="text-[9px] text-textSecondary font-mono">{log.timestamp}</span>
            <button
              type="button"
              onClick={() => handleCopyMessage(log.id, log.message)}
              title="Copy message"
              className="text-textSecondary hover:text-white p-0.5 rounded transition"
            >
              {copiedId === log.id ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
            </button>
          </div>
        </div>

        <FormattedMessage text={log.message} />

        {log.toolResults && log.toolResults.length > 0 && (
          <ToolOutputChips toolResults={log.toolResults} />
        )}
      </div>
    );
  };

  return (
    <div className="w-96 shrink-0 bg-surface border-l border-border flex flex-col h-full text-xs">
      {/* Header Bar */}
      <div className="px-4 py-3 border-b border-border flex items-center justify-between bg-panel/40">
        <div className="flex items-center space-x-2.5 min-w-0">
          <div className="p-1.5 bg-background border border-border rounded-md text-textPrimary shrink-0">
            <Bot className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h3 className="font-semibold text-white text-xs truncate">DeepCode Agent</h3>
            <p className="text-[10px] text-textSecondary font-mono truncate">{selectedModel}</p>
          </div>
        </div>

        <div className="flex items-center space-x-2 shrink-0">
          <span className={`w-2 h-2 rounded-full ${running ? 'bg-amber-400 animate-ping' : 'bg-emerald-400'}`} />
          <span className="text-[10px] text-textSecondary font-mono">
            {running ? 'Running' : 'Ready'}
          </span>
          <button
            type="button"
            onClick={() => {
              const next = !showHistory;
              setShowHistory(next);
              if (next) loadTaskHistory();
            }}
            title="Task History"
            className={`p-1 rounded transition ${showHistory ? 'text-white bg-background' : 'text-textSecondary hover:text-white'}`}
          >
            <History className="w-3.5 h-3.5" />
          </button>
          {agentLogs.length > 0 && (
            <button
              type="button"
              onClick={() => useIDEStore.setState({ agentLogs: [], todoItems: [], currentTaskId: null })}
              title="Clear chat"
              className="p-1 text-textSecondary hover:text-white rounded transition"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Past Task History Drawer */}
      {showHistory && (
        <div className="border-b border-border bg-background/95 p-3 max-h-48 overflow-y-auto space-y-1.5">
          <div className="flex items-center justify-between text-[10px] font-semibold text-textSecondary uppercase tracking-wider mb-1">
            <span>Recent Tasks ({taskHistory.length})</span>
            <button onClick={() => setShowHistory(false)} className="hover:text-white">
              <X className="w-3 h-3" />
            </button>
          </div>
          {taskHistory.length === 0 ? (
            <p className="text-[10px] text-textSecondary italic">No past tasks recorded yet.</p>
          ) : (
            taskHistory.slice(0, 12).map((t) => (
              <div
                key={t.task_id}
                onClick={() => {
                  appendAgentLog({
                    id: `${Date.now()}_hist`,
                    timestamp: new Date().toLocaleTimeString(),
                    agent: `Task ${t.task_id}`,
                    message: `**Request:** ${t.description}\n\n${t.result_summary || `Status: ${t.status}`}`,
                    type: t.status === 'FAILED' ? 'error' : 'info',
                    status: t.status,
                  });
                  setShowHistory(false);
                }}
                className="p-2 rounded border border-border/70 bg-surface hover:border-textSecondary cursor-pointer transition space-y-0.5"
              >
                <div className="flex items-center justify-between text-[10px]">
                  <span className="font-mono text-accent">{t.task_id}</span>
                  <span className="text-[9px] text-textSecondary">{t.status}</span>
                </div>
                <p className="text-[10px] text-textPrimary truncate">{t.description}</p>
              </div>
            ))
          )}
        </div>
      )}

      {/* Activity & Messages */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
        {todoItems.length > 0 && (
          <div className="bg-background border border-border rounded-lg p-3 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-textSecondary uppercase text-[10px] tracking-wider flex items-center gap-1">
                <Sparkles className="w-3 h-3" />
                <span>Workflow Progress</span>
              </span>
              <span className="text-[10px] font-mono text-textSecondary">{currentTaskId}</span>
            </div>

            <div className="space-y-1">
              {todoItems.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-2 px-2 py-1 bg-surface rounded border border-border/60 text-[11px]"
                >
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="font-mono text-textSecondary text-[10px]">#{item.id}</span>
                    <span className="truncate text-textPrimary">{item.description}</span>
                  </div>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[9px] font-semibold shrink-0 ${
                      item.status === 'COMPLETED'
                        ? 'bg-emerald-500/15 text-emerald-400'
                        : item.status === 'IN_PROGRESS'
                        ? 'bg-amber-500/15 text-amber-400 animate-pulse'
                        : item.status === 'FAILED'
                        ? 'bg-red-500/15 text-red-400'
                        : 'text-textSecondary'
                    }`}
                  >
                    {item.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {agentLogs.length === 0 ? (
          <div className="h-48 flex flex-col items-center justify-center text-center p-4 space-y-2 text-textSecondary">
            <Bot className="w-8 h-8 text-textSecondary/40" />
            <p className="font-medium text-xs text-textPrimary">Ready when you are</p>
            <p className="text-[11px] leading-relaxed">
              Ask a quick question in <strong>Chat</strong> mode, or switch to <strong>Agent</strong> mode / pick a skill playbook below to analyze, fix, test, and review code.
            </p>
          </div>
        ) : (
          agentLogs.map(renderLogCard)
        )}
        <div ref={logEndRef} />
      </div>

      {/* Skill Quick Commands */}
      <div className="px-3 py-1.5 border-t border-border flex items-center space-x-1.5 overflow-x-auto bg-panel/30">
        {quickActions.map((qa) => (
          <button
            key={qa.label}
            onClick={() => handleLaunchTask(qa.text, qa.skillId)}
            disabled={running}
            title={qa.text}
            className="bg-background hover:bg-panel text-textSecondary hover:text-white border border-border px-2 py-0.5 rounded text-[10px] font-mono whitespace-nowrap shrink-0 transition disabled:opacity-50"
          >
            {qa.label}
          </button>
        ))}
      </div>

      {/* Composer */}
      <div className="p-3 border-t border-border bg-panel/40">
        <div className="bg-background border border-border focus-within:border-textSecondary rounded-lg p-2.5 transition">
          <textarea
            rows={3}
            value={prompt}
            disabled={running}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleLaunchTask();
              }
            }}
            placeholder="Ask a question (@file to attach) or describe a coding task..."
            className="w-full bg-transparent text-white outline-none text-xs placeholder:text-textSecondary/60 resize-none font-sans leading-relaxed"
          />

          <div className="flex items-center justify-between pt-1.5 border-t border-border/50">
            <div className="flex items-center space-x-1 bg-surface border border-border rounded-md p-0.5 text-[10px]">
              {(['auto', 'chat', 'agent'] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  className={`px-2 py-0.5 rounded capitalize font-medium transition ${
                    mode === m
                      ? 'bg-primary text-white'
                      : 'text-textSecondary hover:text-white'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
            <button
              onClick={() => handleLaunchTask()}
              disabled={running || !prompt.trim()}
              className="bg-primary hover:bg-primary/90 text-white font-semibold px-3 py-1 rounded-md text-xs flex items-center space-x-1 transition disabled:opacity-50"
            >
              <span>{running ? 'Thinking...' : 'Send'}</span>
              <CornerDownLeft className="w-3 h-3" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
