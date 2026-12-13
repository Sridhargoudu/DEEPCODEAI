import React from 'react';
import { X, FileText, Sparkles, Terminal, Code2, Bot, Command, Keyboard } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';
import { MonacoEditor } from './MonacoEditor';

export const EditorPanel: React.FC = () => {
  const { openTabs, activeTabPath, activeDiff } = useIDEStore();

  const activeTab = openTabs.find((t) => t.path === activeTabPath);

  return (
    <div className="flex-1 bg-background flex flex-col h-full overflow-hidden border-r border-border">
      {/* Main Monaco Workspace Editor (single tab bar inside MonacoEditor) or Empty State */}
      <div className="flex-1 relative bg-background flex flex-col overflow-hidden">
        {activeTab || activeDiff ? (
          <MonacoEditor />
        ) : (
          <div className="h-full flex flex-col items-center justify-center p-8 text-center space-y-6 select-none bg-gradient-to-b from-background via-surface/30 to-background">
            <div className="p-4 rounded-2xl bg-gradient-to-br from-indigo-500/10 to-cyan-500/10 border border-indigo-500/20 shadow-glow">
              <Sparkles className="w-12 h-12 text-accent animate-pulse" />
            </div>

            <div className="space-y-1">
              <h2 className="text-xl font-extrabold text-white tracking-tight">DeepCode Studio AI Workspace</h2>
              <p className="text-textSecondary text-xs max-w-sm">
                Autonomous agent pair-programming environment. Select a file or ask AI to generate code.
              </p>
            </div>

            {/* Cursor Shortcuts Cards */}
            <div className="grid grid-cols-2 gap-3 max-w-md w-full text-xs">
              <div className="p-3 bg-panel/60 border border-border rounded-xl flex items-center space-x-3">
                <div className="p-2 bg-indigo-500/20 text-indigo-400 rounded-lg">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="font-bold text-white">Cmd + K</div>
                  <div className="text-[10px] text-textSecondary">Edit Code with AI</div>
                </div>
              </div>

              <div className="p-3 bg-panel/60 border border-border rounded-xl flex items-center space-x-3">
                <div className="p-2 bg-cyan-500/20 text-cyan-400 rounded-lg">
                  <Terminal className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="font-bold text-white">Cmd + J</div>
                  <div className="text-[10px] text-textSecondary">Toggle Terminal</div>
                </div>
              </div>

              <div className="p-3 bg-panel/60 border border-border rounded-xl flex items-center space-x-3">
                <div className="p-2 bg-purple-500/20 text-purple-400 rounded-lg">
                  <Command className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="font-bold text-white">Cmd + Shift + P</div>
                  <div className="text-[10px] text-textSecondary">Command Palette</div>
                </div>
              </div>

              <div className="p-3 bg-panel/60 border border-border rounded-xl flex items-center space-x-3">
                <div className="p-2 bg-emerald-500/20 text-emerald-400 rounded-lg">
                  <Code2 className="w-4 h-4" />
                </div>
                <div className="text-left">
                  <div className="font-bold text-white">Cmd + P</div>
                  <div className="text-[10px] text-textSecondary">Quick Open File</div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
