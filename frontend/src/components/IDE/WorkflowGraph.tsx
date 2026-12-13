import React, { useMemo } from 'react';
import { ReactFlow, Background, Controls, Node, Edge } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { useIDEStore, AgentRunStatus } from '../../store/ideStore';

const STATUS_STYLES: Record<AgentRunStatus, { bg: string; border: string; color: string }> = {
  IDLE:      { bg: '#21262d', border: '#30363d', color: '#c9d1d9' },
  RUNNING:   { bg: '#3b2e0a', border: '#d29922', color: '#f0c05a' },
  COMPLETED: { bg: '#0f2f1e', border: '#2ea043', color: '#56d364' },
  FAILED:    { bg: '#3c1414', border: '#f85149', color: '#ff7b72' },
};

export const WorkflowGraph: React.FC = () => {
  const { activeAgentStatus, currentTaskId, todoItems } = useIDEStore();

  const statusFor = (agent: string): AgentRunStatus => {
    if (activeAgentStatus[agent]) return activeAgentStatus[agent];
    const items = todoItems.filter((t) => t.assigned_agent === agent);
    if (items.some((i) => i.status === 'IN_PROGRESS')) return 'RUNNING';
    if (items.some((i) => i.status === 'FAILED')) return 'FAILED';
    if (items.length > 0 && items.every((i) => i.status === 'COMPLETED')) return 'COMPLETED';
    return 'IDLE';
  };

  const makeStyle = (agent: string, customBg?: string) => {
    const st = statusFor(agent);
    const palette = STATUS_STYLES[st];
    return {
      background: customBg && st === 'IDLE' ? customBg : palette.bg,
      color: st === 'IDLE' && customBg ? '#fff' : palette.color,
      border: `2px solid ${palette.border}`,
      borderRadius: 8,
      padding: 10,
      fontSize: 11,
      fontWeight: 600,
    };
  };

  const nodes: Node[] = useMemo(() => {
    const allDone = todoItems.length > 0 && todoItems.every((i) => i.status === 'COMPLETED');
    return [
      { id: 'planner', position: { x: 300, y: 0 }, data: { label: 'Planner Orchestrator' }, style: makeStyle('PlannerOrchestrator', '#6e40c9') },
      { id: 'RepoAnalyzer', position: { x: 20, y: 110 }, data: { label: `RepoAnalyzer (${statusFor('RepoAnalyzer')})` }, style: makeStyle('RepoAnalyzer') },
      { id: 'SecurityAgent', position: { x: 200, y: 110 }, data: { label: `SecurityAgent (${statusFor('SecurityAgent')})` }, style: makeStyle('SecurityAgent') },
      { id: 'BugFixer', position: { x: 390, y: 110 }, data: { label: `BugFixer (${statusFor('BugFixer')})` }, style: makeStyle('BugFixer') },
      { id: 'FeatureBuilder', position: { x: 560, y: 110 }, data: { label: `FeatureBuilder (${statusFor('FeatureBuilder')})` }, style: makeStyle('FeatureBuilder') },
      { id: 'GitHubAgent', position: { x: 40, y: 220 }, data: { label: `GitHubAgent (${statusFor('GitHubAgent')})` }, style: makeStyle('GitHubAgent') },
      { id: 'TestRunner', position: { x: 220, y: 220 }, data: { label: `TestRunner (${statusFor('TestRunner')})` }, style: makeStyle('TestRunner') },
      { id: 'CodeReviewer', position: { x: 400, y: 220 }, data: { label: `CodeReviewer (${statusFor('CodeReviewer')})` }, style: makeStyle('CodeReviewer') },
      { id: 'DocWriter', position: { x: 570, y: 220 }, data: { label: `DocWriter (${statusFor('DocWriter')})` }, style: makeStyle('DocWriter') },
      {
        id: 'done',
        position: { x: 300, y: 330 },
        data: { label: allDone ? 'Execution Completed' : 'HITL Gate / Final Report' },
        style: {
          background: allDone ? '#238636' : '#1f2937',
          color: '#fff',
          border: `2px solid ${allDone ? '#2ea043' : '#30363d'}`,
          borderRadius: 8,
          padding: 10,
          fontSize: 11,
          fontWeight: 600,
        },
      },
    ];
  }, [activeAgentStatus, todoItems]);

  const edges: Edge[] = useMemo(() => {
    const isRunning = (agent: string) => statusFor(agent) === 'RUNNING';
    return [
      { id: 'e1', source: 'planner', target: 'RepoAnalyzer', animated: isRunning('RepoAnalyzer') },
      { id: 'e2', source: 'planner', target: 'SecurityAgent', animated: isRunning('SecurityAgent') },
      { id: 'e3', source: 'planner', target: 'BugFixer', animated: isRunning('BugFixer') },
      { id: 'e4', source: 'planner', target: 'FeatureBuilder', animated: isRunning('FeatureBuilder') },
      { id: 'e5', source: 'RepoAnalyzer', target: 'GitHubAgent', animated: isRunning('GitHubAgent') },
      { id: 'e6', source: 'BugFixer', target: 'TestRunner', animated: isRunning('TestRunner') },
      { id: 'e7', source: 'FeatureBuilder', target: 'CodeReviewer', animated: isRunning('CodeReviewer') },
      { id: 'e8', source: 'SecurityAgent', target: 'TestRunner', animated: isRunning('TestRunner') },
      { id: 'e9', source: 'CodeReviewer', target: 'DocWriter', animated: isRunning('DocWriter') },
      { id: 'e10', source: 'TestRunner', target: 'done' },
      { id: 'e11', source: 'DocWriter', target: 'done' },
      { id: 'e12', source: 'GitHubAgent', target: 'done' },
    ];
  }, [activeAgentStatus, todoItems]);

  return (
    <div className="flex-1 bg-background h-full relative">
      <div className="absolute top-3 left-3 z-10 bg-surface px-3 py-1.5 rounded border border-border text-xs font-semibold text-textPrimary flex items-center space-x-2">
        <span>LangGraph Live Workflow Graph</span>
        {currentTaskId && (
          <span className="text-[10px] font-mono text-primary">#{currentTaskId}</span>
        )}
      </div>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background color="#30363d" gap={16} />
        <Controls
          style={{
            backgroundColor: '#161b22',
            border: '1px solid #30363d',
            borderRadius: 8,
            overflow: 'hidden',
          }}
        />
      </ReactFlow>
    </div>
  );
};
