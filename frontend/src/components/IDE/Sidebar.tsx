import React from 'react';
import { Files, Search, GitBranch, BookOpen, Bot, Activity, GitFork, Boxes, Settings } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const Sidebar: React.FC = () => {
  const { activeView, setActiveView } = useIDEStore();

  const navItems = [
    { id: 'explorer', label: 'Explorer', icon: Files },
    { id: 'search', label: 'Search', icon: Search },
    { id: 'git', label: 'Source Control', icon: GitBranch },
    { id: 'skills', label: 'Skills', icon: BookOpen },
    { id: 'chat', label: 'AI Composer', icon: Bot },
    { id: 'dashboard', label: 'Telemetry', icon: Activity },
    { id: 'graph', label: 'Workflow', icon: GitFork },
    { id: 'extensions', label: 'Extensions', icon: Boxes },
  ];

  return (
    <aside className="w-14 bg-background border-r border-border flex flex-col justify-between items-center py-3 select-none z-20">
      <div className="flex flex-col items-center space-y-2 w-full px-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeView === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveView(item.id as any)}
              title={item.label}
              className={`relative w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-200 group ${
                isActive
                  ? 'bg-gradient-to-br from-indigo-500/20 to-cyan-500/20 text-white border border-indigo-500/40 shadow-glow'
                  : 'text-textSecondary hover:text-white hover:bg-surface/60'
              }`}
            >
              <Icon className={`w-5 h-5 ${isActive ? 'text-accent' : 'group-hover:scale-110'} transition-transform`} />
              {isActive && (
                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-5 bg-gradient-to-b from-indigo-400 to-cyan-400 rounded-r-full shadow-cyanGlow" />
              )}
            </button>
          );
        })}
      </div>

      <div className="flex flex-col items-center space-y-2 w-full px-2">
        <button
          onClick={() => setActiveView('settings')}
          title="Settings"
          className={`w-10 h-10 rounded-xl flex items-center justify-center transition ${
            activeView === 'settings'
              ? 'bg-primary/20 text-white border border-primary/40'
              : 'text-textSecondary hover:text-white hover:bg-surface/60'
          }`}
        >
          <Settings className="w-5 h-5" />
        </button>
      </div>
    </aside>
  );
};
