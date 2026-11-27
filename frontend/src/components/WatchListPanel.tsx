import React from 'react';
import { Eye, ChevronLeft, ChevronRight, AlertTriangle } from 'lucide-react';
import { WatchListResponse } from '../types';
import { Card, CardHeader, CardContent } from './ui/Card';
import { Badge } from './ui/Badge';
import { EmptyState, LoadingSkeleton } from './Common';

interface WatchListPanelProps {
  data?: WatchListResponse;
  isLoading: boolean;
  page: number;
  onPageChange: (newPage: number) => void;
  onSelectTransaction: (id: number) => void;
}

export const WatchListPanel: React.FC<WatchListPanelProps> = ({
  data,
  isLoading,
  page,
  onPageChange,
  onSelectTransaction,
}) => {
  if (isLoading && !data) {
    return (
      <Card className="p-5">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)] mb-4">Operations Watch List</h3>
        <LoadingSkeleton rows={5} height="h-10" />
      </Card>
    );
  }

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const pages = data?.pages ?? 1;

  return (
    <Card className="h-full flex flex-col justify-between">
      <CardHeader
        title={
          <div className="flex items-center gap-2">
            <Eye className="w-4 h-4 text-[var(--accent)]" />
            <span>Operations Watch List</span>
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-primary)] font-bold">
              {total} exceptions
            </span>
          </div>
        }
        description="Routine cashier events: Voids, Refunds, Cancelled, No-Sales, Drops"
      />

      <CardContent className="flex-1 flex flex-col justify-between">
        {items.length === 0 ? (
          <EmptyState
            title="Clean Watch List"
            description="No voids, refunds, cancelled transactions, or cash drops recorded for this date."
          />
        ) : (
          <div className="space-y-3">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-[var(--text-primary)]">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)] text-[11px] uppercase font-semibold text-[var(--text-muted)]">
                    <th className="pb-2">Time</th>
                    <th className="pb-2">Seq #</th>
                    <th className="pb-2">Event Type</th>
                    <th className="pb-2">Register</th>
                    <th className="pb-2">Staff</th>
                    <th className="pb-2 text-right">Amount ($)</th>
                    <th className="pb-2 pl-4">Exception Reason</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {items.map((item) => (
                    <tr
                      key={item.id}
                      onClick={() => onSelectTransaction(item.id)}
                      className="hover:bg-[var(--surface-hover)] cursor-pointer transition"
                    >
                      <td className="py-2.5 font-mono text-[var(--text-secondary)] whitespace-nowrap">
                        {new Date(item.timestamp).toLocaleTimeString([], {
                          hour: '2-digit',
                          minute: '2-digit',
                          second: '2-digit',
                        })}
                      </td>
                      <td className="py-2.5 font-mono font-bold text-[var(--accent)]">
                        #{item.sequence_no}
                      </td>
                      <td className="py-2.5">
                        <Badge
                          variant={
                            item.type === 'VOID'
                              ? 'neutral'
                              : item.type === 'REFUND'
                              ? 'warning'
                              : item.type === 'NO_SALE'
                              ? 'neutral'
                              : 'accent'
                          }
                          mono
                        >
                          {item.type}
                        </Badge>
                      </td>
                      <td className="py-2.5 font-mono text-[var(--text-secondary)] text-[11px]">{item.device_id}</td>
                      <td className="py-2.5 text-[var(--text-primary)]">Staff #{item.staff_id}</td>
                      <td className="py-2.5 text-right font-mono font-bold text-[var(--text-primary)]">
                        ${item.amount}
                      </td>
                      <td className="py-2.5 pl-4">
                        <div className="flex flex-wrap gap-1">
                          {item.watch_reasons.map((r, idx) => (
                            <span
                              key={idx}
                              className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-[var(--surface-elevated)] text-[var(--text-secondary)] border border-[var(--border-subtle)]"
                            >
                              {r.includes('Flagged') && (
                                <AlertTriangle className="w-3 h-3 text-amber-500 dark:text-amber-400" />
                              )}
                              {r}
                            </span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination Controls */}
            {pages > 1 && (
              <div className="flex items-center justify-between pt-3 border-t border-[var(--border-subtle)] text-xs text-[var(--text-muted)]">
                <span className="font-mono text-[11px]">
                  Page {page} of {pages} ({total} events)
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    disabled={page <= 1}
                    onClick={() => onPageChange(page - 1)}
                    className="p-1 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)] hover:bg-[var(--surface-hover)] disabled:opacity-30 disabled:cursor-not-allowed transition text-[var(--text-primary)]"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>
                  <button
                    disabled={page >= pages}
                    onClick={() => onPageChange(page + 1)}
                    className="p-1 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)] hover:bg-[var(--surface-hover)] disabled:opacity-30 disabled:cursor-not-allowed transition text-[var(--text-primary)]"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
