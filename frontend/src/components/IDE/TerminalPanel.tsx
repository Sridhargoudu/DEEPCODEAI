import React, { useState, useRef, useEffect } from 'react';
import { Terminal as TerminalIcon, Send, Trash2, Folder, Play, Sparkles, CheckCircle2 } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const TerminalPanel: React.FC = () => {
  const { terminalLogs, appendTerminalLog, currentTerminalCwd, setCurrentTerminalCwd } = useIDEStore();
  const [inputCmd, setInputCmd] = useState('');
  const [executing, setExecuting] = useState(false);
  const logContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (logContainerRef.current) {
      logContainerRef.current.scrollTop = logContainerRef.current.scrollHeight;
    }
  }, [terminalLogs]);

  const handleSend = async (cmdToRun?: string) => {
    const cmd = (cmdToRun || inputCmd).trim();
    if (!cmd) return;

    if (cmd === 'cls' || cmd === 'clear') {
      useIDEStore.setState({ terminalLogs: [`[Terminal cleared.]`] });
      setInputCmd('');
      return;
    }

    appendTerminalLog(`${currentTerminalCwd} $ ${cmd}`);
    setInputCmd('');
    setExecuting(true);

    try {
      const res = await fetch('http://localhost:8000/api/sandbox/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: cmd, cwd: currentTerminalCwd }),
      });
      if (res.ok) {
        const data = await res.json();
        if (data.cwd) {
          setCurrentTerminalCwd(data.cwd);
        }
        const out = data.stdout || data.stderr || 'Command executed cleanly.';
        appendTerminalLog(out);
      } else {
        appendTerminalLog(`Error executing command (Exit Code: ${res.status})`);
      }
    } catch (e: any) {
      appendTerminalLog(`Terminal Execution Error: ${e.message}`);
    } finally {
      setExecuting(false);
    }
  };

  const quickCommands = [
    { label: 'dir', cmd: 'dir' },
    { label: 'git status', cmd: 'git status' },
    { label: 'pytest', cmd: 'pytest' },
    { label: 'python --version', cmd: 'python --version' },
    { label: 'clear', cmd: 'clear' },
  ];

  return (
    <div className="h-full bg-background border-t border-border flex flex-col font-mono text-xs text-textPrimary">
      {/* Terminal Header Bar */}
      <div className="bg-surface/80 px-3 py-2 border-b border-border flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <div className="p-1 bg-indigo-500/20 text-indigo-400 rounded">
            <TerminalIcon className="w-3.5 h-3.5" />
          </div>
          <span className="font-bold text-white uppercase text-[11px] tracking-wider">Universal Local Terminal</span>
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
        </div>

        {/* Quick Command Action Chips */}
        <div className="flex items-center space-x-1.5 overflow-x-auto">
          {quickCommands.map((qc) => (
            <button
              key={qc.label}
              onClick={() => handleSend(qc.cmd)}
              disabled={executing}
              className="bg-panel/60 hover:bg-indigo-500/20 text-textSecondary hover:text-indigo-300 px-2 py-0.5 rounded border border-border text-[10px] font-mono flex items-center space-x-1 whitespace-nowrap shrink-0 transition"
            >
              <Play className="w-2.5 h-2.5 text-accent shrink-0" />
              <span>{qc.label}</span>
            </button>
          ))}

          <div className="h-3 w-px bg-border mx-1" />

          {/* Directory Pill */}
          <div className="flex items-center space-x-1.5 bg-background/80 border border-border px-2 py-0.5 rounded text-[11px] text-textSecondary">
            <Folder className="w-3.5 h-3.5 text-warning" />
            <span className="max-w-[200px] truncate font-mono text-[10px]" title={currentTerminalCwd}>
              {currentTerminalCwd}
            </span>
          </div>
        </div>
      </div>

      {/* Terminal Log Output Container */}
      <div ref={logContainerRef} className="flex-1 p-3 overflow-y-auto space-y-1 bg-background">
        {terminalLogs.map((log, index) => (
          <pre key={index} className="whitespace-pre-wrap leading-relaxed text-textPrimary font-mono text-xs">
            {log}
          </pre>
        ))}
      </div>

      {/* Terminal Input Row */}
      <div className="p-2 bg-surface/80 border-t border-border flex items-center space-x-2">
        <span className="text-emerald-400 font-bold text-sm">$</span>
        <input
          type="text"
          value={inputCmd}
          disabled={executing}
          onChange={(e) => setInputCmd(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Type shell command (e.g. dir, cd src, pytest, npm test, python -m deepcode.cli analyze)..."
          className="flex-1 bg-transparent text-white outline-none text-xs placeholder:text-textSecondary/60 font-mono"
        />
        <button onClick={() => handleSend()} disabled={executing} className="p-1.5 hover:text-white text-textSecondary bg-panel hover:bg-indigo-500/20 rounded border border-border transition">
          <Send className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};
