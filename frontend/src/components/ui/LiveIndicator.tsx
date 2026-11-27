import React from 'react';
import { RefreshCw } from 'lucide-react';

interface LiveIndicatorProps {
  lastUpdated?: string;
  isFetching?: boolean;
  className?: string;
}

export const LiveIndicator: React.FC<LiveIndicatorProps> = ({
  lastUpdated,
  isFetching = false,
  className = '',
}) => {
  return (
    <div
      className={`inline-flex items-center gap-2 px-2.5 py-1 rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-xs ${className}`}
      title={lastUpdated ? `Live sync active. Last received: ${lastUpdated}` : 'Live in-store sync active'}
    >
      <span className="relative flex h-2 w-2">
        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
        <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
      </span>
      <span className="text-[11px] font-semibold tracking-wider uppercase text-emerald-500">Live</span>
      {lastUpdated && (
        <span className="text-[11px] font-mono text-[var(--text-secondary)] border-l border-[var(--border-subtle)] pl-2 hidden sm:inline">
          {lastUpdated}
        </span>
      )}
      {isFetching && (
        <RefreshCw className="w-3 h-3 text-[var(--text-muted)] animate-spin ml-0.5" />
      )}
    </div>
  );
};
