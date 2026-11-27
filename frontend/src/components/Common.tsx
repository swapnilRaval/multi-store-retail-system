import React from 'react';
import { AlertTriangle, Inbox, RefreshCw } from 'lucide-react';
import { Badge } from './ui/Badge';

export const LoadingSkeleton: React.FC<{ rows?: number; height?: string }> = ({ rows = 3, height = "h-12" }) => {
  return (
    <div className="space-y-3 animate-pulse p-4">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className={`bg-[var(--surface-elevated)] rounded-lg w-full ${height}`} />
      ))}
    </div>
  );
};

export const EmptyState: React.FC<{
  title: string;
  description: string;
  icon?: React.ReactNode;
}> = ({ title, description, icon }) => {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center bg-[var(--surface-base)] rounded-lg border border-dashed border-[var(--border-strong)] my-4">
      <div className="text-[var(--text-muted)] mb-3">
        {icon || <Inbox className="w-10 h-10 stroke-[1.5]" />}
      </div>
      <h3 className="text-sm font-semibold text-[var(--text-primary)]">{title}</h3>
      <p className="text-xs text-[var(--text-secondary)] mt-1 max-w-sm">{description}</p>
    </div>
  );
};

export const ErrorAlert: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => {
  return (
    <div className="flex items-start gap-3 p-4 rounded-lg bg-rose-500/10 border border-rose-500/25 text-rose-600 dark:text-rose-300 my-4">
      <AlertTriangle className="w-4 h-4 flex-shrink-0 text-rose-500 dark:text-rose-400 mt-0.5" />
      <div className="flex-1 text-xs font-medium">
        <p>{message}</p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="flex items-center gap-1.5 px-2.5 py-1 bg-rose-500/20 hover:bg-rose-500/30 text-rose-700 dark:text-rose-200 rounded text-xs font-medium transition"
        >
          <RefreshCw className="w-3 h-3" /> Retry
        </button>
      )}
    </div>
  );
};

export const StatusBadge: React.FC<{ status: string; type?: string }> = ({ status, type }) => {
  if (status === 'CANCELLED') {
    return <Badge variant="danger" mono>CANCELLED</Badge>;
  }
  if (type === 'REFUND') {
    return <Badge variant="warning" mono>REFUND</Badge>;
  }
  if (type === 'NO_SALE') {
    return <Badge variant="neutral" mono>NO SALE</Badge>;
  }
  if (type === 'CASH_DROP') {
    return <Badge variant="accent" mono>CASH DROP</Badge>;
  }
  return <Badge variant="success" mono>COMPLETED</Badge>;
};
