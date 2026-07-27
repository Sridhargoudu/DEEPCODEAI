import React, { useEffect, useState } from 'react';
import { GitBranch, GitCommit, RefreshCw, Plus, Check } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const GitPanel: React.FC = () => {
  const [gitStatusText, setGitStatusText] = useState('Fetching git status...');
  const [commitMsg, setCommitMsg] = useState('');
  const [loading, setLoading] = useState(false);
  const [committing, setCommitting] = useState(false);

  const fetchStatus = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/api/workspace/git/status');
      if (res.ok) {
        const data = await res.json();
        setGitStatusText(data.status || 'Clean repository.');
      }
    } catch (e: any) {
      setGitStatusText(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  const handleCommit = async () => {
    if (!commitMsg.trim()) return;
    setCommitting(true);
    try {
      const res = await fetch('http://localhost:8000/api/workspace/git/commit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: commitMsg }),
      });
      if (res.ok) {
        const data = await res.json();
        alert(data.result || 'Commit created.');
        setCommitMsg('');
        fetchStatus();
      }
    } catch (e) {
      console.error('Commit error:', e);
    } finally {
      setCommitting(false);
    }
  };

  return (
    <div className="w-80 bg-surface border-r border-border flex flex-col h-full text-xs p-4 overflow-y-auto space-y-4">
      <div className="flex items-center justify-between border-b border-border pb-3">
        <div className="flex items-center space-x-2 font-bold text-textPrimary">
          <GitBranch className="w-4 h-4 text-primary" />
          <span>Source Control (Git)</span>
        </div>
        <button onClick={fetchStatus} className="p-1 hover:text-white text-textSecondary rounded">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Commit Box */}
      <div className="space-y-2 bg-background p-3 rounded border border-border">
        <label className="font-bold text-textPrimary">Message (Ctrl+Enter to commit)</label>
        <textarea
          rows={3}
          value={commitMsg}
          onChange={(e) => setCommitMsg(e.target.value)}
          placeholder="Commit message (e.g. feat: add dynamic user API key settings)..."
          className="w-full bg-surface border border-border text-textPrimary p-2 rounded outline-none focus:border-primary text-xs font-mono"
        />
        <button
          onClick={handleCommit}
          disabled={committing || !commitMsg.trim()}
          className="w-full bg-success hover:bg-success/80 text-white font-bold p-2 rounded transition flex items-center justify-center space-x-2"
        >
          <GitCommit className="w-4 h-4" />
          <span>{committing ? 'Committing...' : 'Commit & Stage Changes'}</span>
        </button>
      </div>

      {/* Active Git Status Details */}
      <div className="space-y-2">
        <span className="font-bold text-textPrimary uppercase tracking-wider text-[10px]">Git Repository Status</span>
        <pre className="p-3 bg-background border border-border rounded font-mono text-[11px] leading-relaxed text-textPrimary whitespace-pre-wrap overflow-x-auto max-h-80">
          {gitStatusText}
        </pre>
      </div>
    </div>
  );
};
