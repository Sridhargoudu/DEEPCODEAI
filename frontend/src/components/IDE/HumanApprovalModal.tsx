import React from 'react';
import { ShieldAlert, Check, X } from 'lucide-react';
import { useIDEStore } from '../../store/ideStore';

export const HumanApprovalModal: React.FC = () => {
  const { pendingApproval, setPendingApproval } = useIDEStore();

  if (!pendingApproval) return null;

  const handleDecision = async (decision: 'APPROVED' | 'REJECTED') => {
    try {
      await fetch('http://localhost:8000/api/agents/approval', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          approval_id: pendingApproval.approval_id,
          decision: decision,
        }),
      });
    } catch (e) {
      console.error('Approval submission error:', e);
    } finally {
      setPendingApproval(null);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4 select-none">
      <div className="bg-surface border border-warning/50 rounded-xl p-5 max-w-md w-full shadow-2xl space-y-4">
        <div className="flex items-center space-x-3 text-warning">
          <ShieldAlert className="w-6 h-6 animate-pulse" />
          <h3 className="font-bold text-sm text-white">Human Approval Gate Required</h3>
        </div>

        <div className="space-y-2 text-xs text-textPrimary bg-background p-3 rounded border border-border">
          <div>
            <span className="text-textSecondary">Action Type:</span>{' '}
            <strong className="text-accent">{pendingApproval.action_type}</strong>
          </div>
          <div>
            <span className="text-textSecondary">Description:</span>
            <p className="mt-1 font-mono text-[11px] leading-relaxed text-textPrimary">
              {pendingApproval.description}
            </p>
          </div>
        </div>

        <p className="text-[11px] text-textSecondary italic">
          An AI subagent requested a high-impact operation. Approval from developer is required to proceed.
        </p>

        <div className="flex items-center justify-end space-x-3 pt-2">
          <button
            onClick={() => handleDecision('REJECTED')}
            className="flex items-center space-x-1 px-3 py-1.5 rounded bg-danger/20 hover:bg-danger/40 text-danger border border-danger/40 font-semibold text-xs transition"
          >
            <X className="w-3.5 h-3.5" />
            <span>Reject Action</span>
          </button>
          <button
            onClick={() => handleDecision('APPROVED')}
            className="flex items-center space-x-1 px-4 py-1.5 rounded bg-success hover:bg-success/80 text-white font-semibold text-xs transition shadow"
          >
            <Check className="w-3.5 h-3.5" />
            <span>Approve & Execute</span>
          </button>
        </div>
      </div>
    </div>
  );
};
