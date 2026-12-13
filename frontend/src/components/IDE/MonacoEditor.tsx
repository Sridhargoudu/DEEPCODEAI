import React, { useState } from 'react';
import Editor, { DiffEditor } from '@monaco-editor/react';
import { X, Save, Check, Ban } from 'lucide-react';
import { useIDEStore, API_BASE } from '../../store/ideStore';

export const MonacoEditor: React.FC = () => {
  const { openTabs, activeTabPath, setActiveTab, closeTab, updateTabContent, activeDiff, setActiveDiff } = useIDEStore();
  const [savedNotice, setSavedNotice] = useState(false);

  const activeTab = openTabs.find((t) => t.path === activeTabPath);

  const handleSave = async () => {
    if (!activeTab) return;
    try {
      const res = await fetch(`${API_BASE}/api/workspace/file`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: activeTab.path, content: activeTab.content }),
      });
      if (res.ok) {
        setSavedNotice(true);
        setTimeout(() => setSavedNotice(false), 1800);
      }
    } catch (e) {
      console.error('Save failed:', e);
    }
  };

  const handleAcceptDiff = async () => {
    if (!activeDiff) return;
    try {
      await fetch(`${API_BASE}/api/workspace/file`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: activeDiff.newPath, content: activeDiff.newContent }),
      });
      updateTabContent(activeDiff.newPath, activeDiff.newContent);
      setActiveDiff(null);
    } catch (e) {
      console.error('Accept diff failed:', e);
    }
  };

  return (
    <div className="flex-1 flex flex-col bg-background h-full overflow-hidden">
      {/* Editor Tabs Header */}
      <div className="flex items-center bg-surface border-b border-border overflow-x-auto select-none">
        {activeDiff && (
          <div className="flex items-center space-x-2 px-3 py-2 bg-accent/20 text-accent border-r border-border text-xs font-bold">
            <span>Diff Preview: {activeDiff.newPath}</span>
            <button onClick={() => setActiveDiff(null)} className="p-0.5 hover:bg-panel rounded">
              <X className="w-3 h-3 text-textSecondary hover:text-white" />
            </button>
          </div>
        )}

        {openTabs.map((tab) => {
          const isActive = tab.path === activeTabPath && !activeDiff;
          return (
            <div
              key={tab.path}
              onClick={() => {
                setActiveDiff(null);
                setActiveTab(tab.path);
              }}
              className={`flex items-center space-x-2 px-3 py-2 border-r border-border text-xs cursor-pointer ${
                isActive
                  ? 'bg-background text-primary border-t-2 border-t-primary'
                  : 'text-textSecondary hover:bg-background/50 hover:text-textPrimary'
              }`}
            >
              <span>{tab.title}</span>
              {tab.isDirty && <span className="w-1.5 h-1.5 rounded-full bg-accent" />}
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  closeTab(tab.path);
                }}
                className="p-0.5 hover:bg-panel rounded"
              >
                <X className="w-3 h-3 text-textSecondary hover:text-white" />
              </button>
            </div>
          );
        })}
      </div>

      {/* Monaco Canvas */}
      <div className="flex-1 relative">
        {activeDiff ? (
          <div className="h-full flex flex-col">
            <div className="bg-panel p-2 flex items-center justify-between border-b border-border text-xs px-4">
              <span className="font-bold text-accent">Side-by-Side Agent Code Diff Preview</span>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setActiveDiff(null)}
                  className="px-3 py-1 rounded bg-danger/20 text-danger border border-danger/40 font-bold hover:bg-danger/40 flex items-center space-x-1"
                >
                  <Ban className="w-3 h-3" />
                  <span>Reject Diff</span>
                </button>
                <button
                  onClick={handleAcceptDiff}
                  className="px-3 py-1 rounded bg-success text-white font-bold hover:bg-success/80 flex items-center space-x-1"
                >
                  <Check className="w-3 h-3" />
                  <span>Accept & Apply Diff</span>
                </button>
              </div>
            </div>
            <div className="flex-1">
              <DiffEditor
                height="100%"
                original={activeDiff.oldContent}
                modified={activeDiff.newContent}
                theme="vs-dark"
                options={{
                  renderSideBySide: true,
                  automaticLayout: true,
                }}
              />
            </div>
          </div>
        ) : activeTab ? (
          <>
            <Editor
              height="100%"
              language={activeTab.language}
              theme="vs-dark"
              value={activeTab.content}
              onChange={(value) => updateTabContent(activeTab.path, value || '')}
              options={{
                fontSize: 13,
                fontFamily: 'Fira Code, Consolas, monospace',
                minimap: { enabled: true },
                automaticLayout: true,
                scrollBeyondLastLine: false,
                lineNumbers: 'on',
                smoothScrolling: true,
                cursorBlinking: 'smooth',
              }}
            />
            <button
              onClick={handleSave}
              className="absolute top-3 right-5 bg-panel hover:bg-border text-textPrimary px-2.5 py-1 rounded border border-border flex items-center space-x-1 text-xs shadow"
            >
              {savedNotice ? <Check className="w-3 h-3 text-emerald-400" /> : <Save className="w-3 h-3" />}
              <span>{savedNotice ? 'Saved' : 'Save'}</span>
            </button>
          </>
        ) : (
          <div className="flex items-center justify-center h-full text-textSecondary italic text-xs">
            No file open. Select a file from the explorer or ask AI Chat.
          </div>
        )}
      </div>
    </div>
  );
};
