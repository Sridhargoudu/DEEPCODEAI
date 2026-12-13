'use client';

import React, { useEffect } from 'react';
import { Header } from '../components/IDE/Header';
import { Sidebar } from '../components/IDE/Sidebar';
import { FileExplorer } from '../components/IDE/FileExplorer';
import { MonacoEditor } from '../components/IDE/MonacoEditor';
import { TerminalPanel } from '../components/IDE/TerminalPanel';
import { AgentChatPanel } from '../components/IDE/AgentChatPanel';
import { AgentDashboard } from '../components/IDE/AgentDashboard';
import { WorkflowGraph } from '../components/IDE/WorkflowGraph';
import { SettingsPanel } from '../components/IDE/SettingsPanel';
import { GitPanel } from '../components/IDE/GitPanel';
import { GlobalSearchPanel } from '../components/IDE/GlobalSearchPanel';
import { ExtensionsPanel } from '../components/IDE/ExtensionsPanel';
import { SkillsPanel } from '../components/IDE/SkillsPanel';
import { HumanApprovalModal } from '../components/IDE/HumanApprovalModal';
import { EditorPanel } from '../components/IDE/EditorPanel';
import { useIDEStore } from '../store/ideStore';

export default function IDEPage() {
  const { activeView, fetchWorkspaceInfo, fetchSettings, fetchSkills } = useIDEStore();

  useEffect(() => {
    fetchWorkspaceInfo();
    fetchSettings();
    fetchSkills();
  }, []);

  return (
    <div className="flex flex-col h-screen w-screen bg-background overflow-hidden text-textPrimary">
      {/* Top Navigation Header */}
      <Header />

      {/* Main IDE Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Activity Bar */}
        <Sidebar />

        {/* Dynamic Sidebar View */}
        {(activeView === 'explorer' || activeView === 'chat') && <FileExplorer />}
        {activeView === 'search' && <GlobalSearchPanel />}
        {activeView === 'git' && <GitPanel />}
        {activeView === 'skills' && <SkillsPanel />}
        {activeView === 'dashboard' && <AgentDashboard />}
        {activeView === 'graph' && <WorkflowGraph />}
        {activeView === 'extensions' && <ExtensionsPanel />}
        {activeView === 'settings' && <SettingsPanel />}

        {/* Center Editor & Bottom Panel Container */}
        <div className="flex-1 flex flex-col h-full overflow-hidden">
          {/* Monaco Code Editor Container */}
          <div className="flex-1 h-3/5">
            <EditorPanel />
          </div>

          {/* Bottom Panel (Terminal / Logs / Diffs) */}
          <div className="h-2/5 border-t border-border">
            <TerminalPanel />
          </div>
        </div>

        {/* AI Prompt Composer & Agent Right Panel */}
        <AgentChatPanel />
      </div>

      {/* HITL Safety Gate Modal */}
      <HumanApprovalModal />
    </div>
  );
}
