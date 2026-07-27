import React, { useState } from 'react';
import { Sparkles, FolderOpen, Play, CheckCircle2, Settings, Terminal, Shield, GitBranch } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const Header: React.FC = () => {
  const {
    activeWorkspacePath,
    selectedProvider,
    selectedModel,
    setActiveView,
    currentTaskId,
  } = useIDEStore();

  const folderName = activeWorkspacePath.replace(/\\/g, '/').split('/').pop() || activeWorkspacePath;

  return (
    <header className="h-12 bg-background border-b border-border px-4 flex items-center justify-between select-none z-30">
      {/* Brand & Project Title */}
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-2 bg-gradient-to-r from-indigo-500/20 to-cyan-500/20 border border-indigo-500/30 px-2.5 py-1 rounded-lg">
          <Sparkles className="w-4 h-4 text-accent animate-pulse" />
          <span className="font-extrabold text-sm tracking-tight text-white bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-100 to-indigo-300">
            DeepCode Studio
          </span>
          <span className="bg-primary/20 text-primary border border-primary/30 text-[9px] font-mono font-bold px-1.5 py-0.5 rounded uppercase">
            v1.0 Pro
          </span>
        </div>

        <div className="h-4 w-px bg-border mx-1" />

        {/* Active Workspace Pill */}
        <div
          onClick={() => setActiveView('explorer')}
          className="flex items-center space-x-2 bg-surface/60 hover:bg-surface border border-border px-3 py-1 rounded-md text-xs cursor-pointer transition text-textSecondary hover:text-white group"
        >
          <FolderOpen className="w-3.5 h-3.5 text-warning group-hover:scale-110 transition" />
          <span className="font-mono text-textPrimary font-semibold text-[11px] truncate max-w-[260px]" title={activeWorkspacePath}>
            {folderName}
          </span>
          <span className="text-[10px] text-textSecondary hidden sm:inline">({activeWorkspacePath})</span>
        </div>
      </div>

      {/* Center Status Banner */}
      <div className="hidden md:flex items-center space-x-2">
        <div className="flex items-center space-x-2 bg-panel/60 border border-border px-3 py-1 rounded-full text-xs text-textSecondary">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
          <span className="text-[11px] font-medium text-textPrimary">
            {currentTaskId ? `Task #${currentTaskId} Active` : 'Agents Standing By'}
          </span>
        </div>
      </div>

      {/* Provider Selector & Actions */}
      <div className="flex items-center space-x-3">
        {/* Model Provider Pill */}
        <div
          onClick={() => setActiveView('settings')}
          className="flex items-center space-x-2 bg-surface hover:bg-panel border border-border px-2.5 py-1 rounded-md text-xs cursor-pointer transition text-textSecondary hover:text-white"
        >
          <span className="w-2 h-2 rounded-full bg-cyan-400" />
          <span className="font-semibold text-textPrimary uppercase text-[10px]">{selectedProvider}</span>
          <span className="text-[10px] text-accent font-mono">{selectedModel}</span>
        </div>

        {/* Settings Button */}
        <button
          onClick={() => setActiveView('settings')}
          className="p-1.5 bg-surface hover:bg-panel text-textSecondary hover:text-white border border-border rounded-md transition"
          title="IDE & Agent Settings"
        >
          <Settings className="w-4 h-4" />
        </button>
      </div>
    </header>
  );
};
