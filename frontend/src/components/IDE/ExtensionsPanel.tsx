import React from 'react';
import { Blocks, CheckCircle2, Circle, Download } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const ExtensionsPanel: React.FC = () => {
  const { extensions, toggleExtension } = useIDEStore();

  return (
    <div className="w-80 bg-surface border-r border-border flex flex-col h-full text-xs p-4 overflow-y-auto space-y-4">
      <div className="border-b border-border pb-3 font-bold text-textPrimary flex items-center space-x-2">
        <Blocks className="w-4 h-4 text-accent" />
        <span>Extensions & Plugin Registry</span>
      </div>

      <p className="text-textSecondary text-[11px]">
        Extend DeepCode Studio with custom language servers, linters, formatters, and MCP connectors.
      </p>

      <div className="space-y-3">
        {extensions.map((ext) => (
          <div key={ext.id} className="p-3 bg-background border border-border rounded-lg space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-textPrimary">{ext.name}</span>
              <span className="text-[10px] text-textSecondary bg-surface px-1.5 py-0.5 rounded">
                v{ext.version}
              </span>
            </div>
            <p className="text-textSecondary text-[11px] leading-tight">{ext.description}</p>
            <div className="flex items-center justify-between pt-1">
              <span className="text-[10px] text-textSecondary italic">By {ext.author}</span>
              <button
                onClick={() => toggleExtension(ext.id)}
                className={`px-2.5 py-1 rounded text-[11px] font-bold flex items-center space-x-1 transition ${
                  ext.installed
                    ? 'bg-success/20 text-success border border-success/40'
                    : 'bg-primary hover:bg-primary/80 text-white'
                }`}
              >
                {ext.installed ? (
                  <>
                    <CheckCircle2 className="w-3 h-3" />
                    <span>Enabled</span>
                  </>
                ) : (
                  <>
                    <Download className="w-3 h-3" />
                    <span>Install</span>
                  </>
                )}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
