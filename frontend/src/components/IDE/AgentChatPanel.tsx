import React, { useState, useEffect, useRef } from 'react';
import { Bot, Send, Sparkles, Code2, Play, Terminal, ShieldAlert, Cpu, Wrench, CheckCircle2, ChevronRight, CornerDownLeft } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const AgentChatPanel: React.FC = () => {
  const {
    agentLogs,
    appendAgentLog,
    currentTaskId,
    setCurrentTaskId,
    todoItems,
    setTodoItems,
    updateTodoStatus,
    selectedProvider,
    selectedModel,
    activeWorkspacePath,
    recordRouterMetric,
    updateRouterMetricsSummary,
    setCurrentTaskId: setTaskId,
  } = useIDEStore();

  const [prompt, setPrompt] = useState('');
  const [running, setRunning] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  // ── WebSocket connection for real-time agent + router events ──────────
  useEffect(() => {
    const connect = () => {
      const ws = new WebSocket('ws://localhost:8000/ws/ide');
      wsRef.current = ws;

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          const { type, payload } = msg;

          if (type === 'router:metric') {
            recordRouterMetric(payload);
          } else if (type === 'router:metrics_summary') {
            updateRouterMetricsSummary(payload);
          } else if (type === 'task:completed' && payload?.router_metrics) {
            updateRouterMetricsSummary(payload.router_metrics);
          } else if (type === 'agent:log') {
            appendAgentLog({
              id: Date.now().toString(),
              timestamp: new Date().toLocaleTimeString(),
              agent: 'PlannerOrchestrator',
              message: payload.message || '',
              type: 'info',
            });
          } else if (type === 'task:failed') {
            appendAgentLog({
              id: Date.now().toString(),
              timestamp: new Date().toLocaleTimeString(),
              agent: 'System',
              message: `Task ${payload.task_id} failed: ${payload.error}`,
              type: 'error',
            });
            setRunning(false);
          }
        } catch {
          // Ignore parse errors
        }
      };

      ws.onclose = () => {
        // Auto-reconnect after 3 s
        setTimeout(connect, 3000);
      };
    };

    connect();
    return () => wsRef.current?.close();
  }, []);


  const handleLaunchTask = async (customPrompt?: string) => {
    const text = (customPrompt || prompt).trim();
    if (!text) return;

    setPrompt('');
    setRunning(true);

    appendAgentLog({
      id: Date.now().toString(),
      timestamp: new Date().toLocaleTimeString(),
      agent: 'User',
      message: text,
      type: 'info',
    });

    try {
      const res = await fetch('http://localhost:8000/api/agents/task', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_request: text,
          provider: selectedProvider,
          model_name: selectedModel,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        setCurrentTaskId(data.task_id);
        if (data.todo) {
          setTodoItems(data.todo);
        }
        appendAgentLog({
          id: (Date.now() + 1).toString(),
          timestamp: new Date().toLocaleTimeString(),
          agent: 'PlannerOrchestrator',
          message: `Task #${data.task_id} planned successfully. Initiating LangGraph agent swarm execution...`,
          type: 'success',
        });
      } else {
        appendAgentLog({
          id: (Date.now() + 1).toString(),
          timestamp: new Date().toLocaleTimeString(),
          agent: 'System',
          message: `Error launching task: HTTP ${res.status}`,
          type: 'error',
        });
      }
    } catch (e: any) {
      appendAgentLog({
        id: (Date.now() + 1).toString(),
        timestamp: new Date().toLocaleTimeString(),
        agent: 'System',
        message: `Connection Error: ${e.message}`,
        type: 'error',
      });
    } finally {
      setRunning(false);
    }
  };

  const quickPrompts = [
    { label: '/analyze repo', text: 'Scan current repository structure and provide architectural summary.' },
    { label: '/fix bug', text: 'Identify and fix failing pytest tests or errors in workspace.' },
    { label: '/refactor', text: 'Refactor code for performance, readability, and modern PEP 8 standards.' },
    { label: '/test runner', text: 'Run full project unit test suite and generate coverage report.' },
  ];

  return (
    <div className="w-80 bg-surface/90 border-l border-border flex flex-col h-full select-none text-xs backdrop-blur-md">
      {/* Header Bar */}
      <div className="p-3 border-b border-border flex items-center justify-between bg-panel/50">
        <div className="flex items-center space-x-2">
          <div className="p-1.5 bg-gradient-to-br from-indigo-500 to-cyan-500 rounded-md text-white shadow-glow">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h3 className="font-bold text-white text-xs flex items-center space-x-1">
              <span>DeepCode Agent</span>
              <span className="text-[10px] text-accent font-mono">({selectedModel})</span>
            </h3>
            <p className="text-[10px] text-textSecondary">LangGraph Autonomous Swarm Engine</p>
          </div>
        </div>

        <div className="flex items-center space-x-1">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          <span className="text-[10px] text-emerald-400 font-mono font-semibold">Active</span>
        </div>
      </div>

      {/* Agent Activity & Todo Execution Feed */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {todoItems.length > 0 && (
          <div className="bg-panel/70 border border-indigo-500/30 rounded-xl p-3 space-y-2 shadow-glow">
            <div className="flex items-center justify-between">
              <span className="font-bold text-white uppercase text-[10px] tracking-wider flex items-center space-x-1">
                <Sparkles className="w-3 h-3 text-accent" />
                <span>Active Task Workflow</span>
              </span>
              <span className="text-[10px] font-mono text-primary">#{currentTaskId}</span>
            </div>

            <div className="space-y-1.5">
              {todoItems.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between p-1.5 bg-background/80 rounded-lg border border-border text-[11px]"
                >
                  <div className="flex items-center space-x-2 truncate">
                    <span className="font-mono font-bold text-accent text-[10px]">#{item.id}</span>
                    <span className="truncate text-textPrimary">{item.description}</span>
                  </div>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${
                      item.status === 'COMPLETED'
                        ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                        : item.status === 'IN_PROGRESS'
                        ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30 animate-pulse'
                        : 'bg-slate-700/50 text-slate-400'
                    }`}
                  >
                    {item.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Conversation Logs */}
        {agentLogs.length === 0 ? (
          <div className="h-48 flex flex-col items-center justify-center text-center p-4 space-y-2 text-textSecondary">
            <Sparkles className="w-8 h-8 text-primary/40 animate-pulse" />
            <p className="font-medium text-xs text-textPrimary">Ask DeepCode Assistant</p>
            <p className="text-[11px] leading-relaxed">
              Describe features to code, bugs to debug, tests to execute, or code reviews to run.
            </p>
          </div>
        ) : (
          agentLogs.map((log) => (
            <div
              key={log.id}
              className={`p-2.5 rounded-xl border ${
                log.agent === 'User'
                  ? 'bg-primary/10 border-primary/30 text-white ml-4'
                  : log.type === 'error'
                  ? 'bg-danger/10 border-danger/30 text-danger'
                  : 'bg-panel/60 border-border text-textPrimary'
              }`}
            >
              <div className="flex items-center justify-between mb-1 text-[10px]">
                <span className="font-bold text-accent flex items-center space-x-1">
                  <Bot className="w-3 h-3" />
                  <span>{log.agent}</span>
                </span>
                <span className="text-textSecondary font-mono">{log.timestamp}</span>
              </div>
              <p className="whitespace-pre-wrap leading-relaxed text-[11px]">{log.message}</p>
            </div>
          ))
        )}
      </div>

      {/* Quick Slash Commands */}
      <div className="px-3 py-1.5 border-t border-border flex items-center space-x-1.5 overflow-x-auto bg-panel/30">
        {quickPrompts.map((qp) => (
          <button
            key={qp.label}
            onClick={() => handleLaunchTask(qp.text)}
            disabled={running}
            className="bg-background/80 hover:bg-primary/20 text-textSecondary hover:text-primary border border-border hover:border-primary/40 px-2 py-0.5 rounded-full text-[10px] font-mono whitespace-nowrap transition"
          >
            {qp.label}
          </button>
        ))}
      </div>

      {/* Floating Cursor-Style Prompt Composer Input Container */}
      <div className="p-3 border-t border-border bg-panel/60 space-y-2">
        <div className="relative bg-background border border-indigo-500/30 focus-within:border-indigo-500 focus-within:shadow-glow rounded-xl p-2.5 transition">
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
            placeholder="Ask AI agent to build a feature, debug code, or run commands (Cmd + K)..."
            className="w-full bg-transparent text-white outline-none text-xs placeholder:text-textSecondary/60 resize-none font-sans leading-relaxed"
          />

          <div className="flex items-center justify-between pt-1 border-t border-border/50">
            <span className="text-[10px] text-textSecondary font-mono">Shift + Enter for new line</span>
            <button
              onClick={() => handleLaunchTask()}
              disabled={running || !prompt.trim()}
              className="bg-gradient-to-r from-indigo-500 to-cyan-500 hover:from-indigo-600 hover:to-cyan-600 text-white font-bold px-3 py-1 rounded-lg text-xs flex items-center space-x-1 shadow-glow transition disabled:opacity-50"
            >
              <span>{running ? 'Planning...' : 'Generate'}</span>
              <CornerDownLeft className="w-3 h-3" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
