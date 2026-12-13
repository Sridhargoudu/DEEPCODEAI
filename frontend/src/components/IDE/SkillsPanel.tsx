import React, { useState, useEffect } from 'react';
import { BookOpen, Play, ChevronDown, ChevronUp, Cpu, Sparkles, RefreshCw } from 'lucide-react';
import { useIDEStore, API_BASE, SkillDefinition } from '../../store/ideStore';

export const SkillsPanel: React.FC = () => {
  const {
    skills,
    fetchSkills,
    selectedProvider,
    selectedModel,
    setCurrentTaskId,
    setTodoItems,
    appendAgentLog,
    resetAgentStatuses,
  } = useIDEStore();

  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [launchingId, setLaunchingId] = useState<string | null>(null);

  useEffect(() => {
    if (skills.length === 0) {
      fetchSkills();
    }
  }, [skills.length, fetchSkills]);

  const handleRunSkill = async (skill: SkillDefinition) => {
    setLaunchingId(skill.id);
    resetAgentStatuses();

    appendAgentLog({
      id: Date.now().toString(),
      timestamp: new Date().toLocaleTimeString(),
      agent: 'User',
      message: `${skill.command} (${skill.title}): ${skill.default_prompt}`,
      type: 'info',
    });

    try {
      const res = await fetch(`${API_BASE}/api/agents/task`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_request: skill.default_prompt,
          skill_id: skill.id,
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
          message: `Launched skill playbook '${skill.title}' as task #${data.task_id}`,
          type: 'success',
        });
      } else {
        appendAgentLog({
          id: (Date.now() + 1).toString(),
          timestamp: new Date().toLocaleTimeString(),
          agent: 'System',
          message: `Failed to launch skill '${skill.id}': HTTP ${res.status}`,
          type: 'error',
        });
      }
    } catch (e: any) {
      appendAgentLog({
        id: (Date.now() + 1).toString(),
        timestamp: new Date().toLocaleTimeString(),
        agent: 'System',
        message: `Connection error launching skill: ${e.message}`,
        type: 'error',
      });
    } finally {
      setLaunchingId(null);
    }
  };

  return (
    <div className="w-80 bg-surface border-r border-border flex flex-col h-full text-xs overflow-y-auto">
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div>
          <h2 className="text-sm font-bold text-textPrimary flex items-center space-x-2">
            <BookOpen className="w-4 h-4 text-accent" />
            <span>Agent Skills ({skills.length})</span>
          </h2>
          <p className="text-textSecondary text-[10px] mt-1">
            Executable Markdown playbooks from skills/*.md
          </p>
        </div>
        <button
          onClick={() => fetchSkills()}
          className="p-1.5 text-textSecondary hover:text-white rounded hover:bg-panel transition"
          title="Refresh Skills"
        >
          <RefreshCw className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="p-3 space-y-2.5 flex-1 overflow-y-auto">
        {skills.length === 0 ? (
          <div className="text-center text-textSecondary p-6 space-y-2">
            <Sparkles className="w-6 h-6 mx-auto text-primary/40" />
            <p className="text-[11px]">No skills loaded. Ensure the backend server is running.</p>
          </div>
        ) : (
          skills.map((skill) => {
            const isExpanded = expandedId === skill.id;
            return (
              <div
                key={skill.id}
                className="bg-background border border-border rounded-lg p-3 space-y-2 hover:border-primary/40 transition"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center space-x-1.5">
                      <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-primary/15 text-primary font-bold">
                        {skill.command}
                      </span>
                      <span className="font-bold text-textPrimary text-[11px] truncate">
                        {skill.title}
                      </span>
                    </div>
                    <p className="text-[10px] text-textSecondary mt-1 leading-snug">
                      {skill.purpose}
                    </p>
                  </div>
                </div>

                <div className="flex items-center justify-between pt-1">
                  <span className="flex items-center space-x-1 text-[10px] text-accent font-mono">
                    <Cpu className="w-3 h-3" />
                    <span>{skill.primary_agent}</span>
                  </span>

                  <div className="flex items-center space-x-1.5">
                    <button
                      onClick={() => setExpandedId(isExpanded ? null : skill.id)}
                      className="text-[10px] text-textSecondary hover:text-white px-1.5 py-0.5 rounded border border-border flex items-center space-x-1"
                    >
                      <span>Steps</span>
                      {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                    </button>
                    <button
                      onClick={() => handleRunSkill(skill)}
                      disabled={launchingId === skill.id}
                      className="bg-primary hover:bg-primary/80 disabled:opacity-50 text-white font-bold px-2.5 py-1 rounded text-[10px] flex items-center space-x-1 transition"
                    >
                      <Play className="w-2.5 h-2.5" />
                      <span>{launchingId === skill.id ? 'Running...' : 'Run'}</span>
                    </button>
                  </div>
                </div>

                {isExpanded && skill.workflow_steps.length > 0 && (
                  <div className="border-t border-border pt-2 space-y-1">
                    {skill.workflow_steps.map((step, idx) => (
                      <div key={idx} className="text-[10px] text-textPrimary flex items-start space-x-1.5">
                        <span className="text-primary font-mono font-bold">{idx + 1}.</span>
                        <span>{step}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};
