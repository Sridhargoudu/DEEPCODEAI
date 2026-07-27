import React from 'react';
import { ReactFlow, Background, Controls } from '@xyflow/react';
import '@xyflow/react/dist/style.css';

const initialNodes = [
  { id: 'planner', position: { x: 250, y: 0 }, data: { label: 'Planner Agent (Coordinator)' }, style: { background: '#ab7ff8', color: '#fff', borderRadius: 8, padding: 10 } },
  { id: 'repo', position: { x: 50, y: 100 }, data: { label: 'RepoAnalyzer' }, style: { background: '#21262d', color: '#c9d1d9', border: '1px solid #30363d', borderRadius: 8, padding: 10 } },
  { id: 'bugfix', position: { x: 250, y: 100 }, data: { label: 'BugFixer' }, style: { background: '#21262d', color: '#c9d1d9', border: '1px solid #30363d', borderRadius: 8, padding: 10 } },
  { id: 'feature', position: { x: 450, y: 100 }, data: { label: 'FeatureBuilder' }, style: { background: '#21262d', color: '#c9d1d9', border: '1px solid #30363d', borderRadius: 8, padding: 10 } },
  { id: 'testing', position: { x: 150, y: 200 }, data: { label: 'TestingAgent' }, style: { background: '#21262d', color: '#c9d1d9', border: '1px solid #30363d', borderRadius: 8, padding: 10 } },
  { id: 'review', position: { x: 350, y: 200 }, data: { label: 'CodeReviewer' }, style: { background: '#21262d', color: '#c9d1d9', border: '1px solid #30363d', borderRadius: 8, padding: 10 } },
  { id: 'done', position: { x: 250, y: 300 }, data: { label: 'Execution Completed' }, style: { background: '#238636', color: '#fff', borderRadius: 8, padding: 10 } },
];

const initialEdges = [
  { id: 'e1', source: 'planner', target: 'repo', animated: true },
  { id: 'e2', source: 'planner', target: 'bugfix', animated: true },
  { id: 'e3', source: 'planner', target: 'feature', animated: true },
  { id: 'e4', source: 'repo', target: 'testing' },
  { id: 'e5', source: 'feature', target: 'review' },
  { id: 'e6', source: 'testing', target: 'done' },
  { id: 'e7', source: 'review', target: 'done' },
];

export const WorkflowGraph: React.FC = () => {
  return (
    <div className="flex-1 bg-background h-full relative">
      <div className="absolute top-3 left-3 z-10 bg-surface px-3 py-1.5 rounded border border-border text-xs font-semibold text-textPrimary">
        LangGraph Workflow Orchestration Graph
      </div>
      <ReactFlow nodes={initialNodes} edges={initialEdges} fitView>
        <Background color="#30363d" gap={16} />
        <Controls />
      </ReactFlow>
    </div>
  );
};
