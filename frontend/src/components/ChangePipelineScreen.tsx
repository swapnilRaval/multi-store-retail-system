import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { GitCommit, Clock, CheckCircle2, XCircle, AlertTriangle, RefreshCw, FileCode, Edit3, X, ArrowRight, Copy, Check } from 'lucide-react';
import { fetchPriceChanges, fixAndResendPriceChange } from '../api/client';
import { PriceChangeRecord, PriceChangeItemInput } from '../types';
import { Card } from './ui/Card';
import { Badge } from './ui/Badge';
import { StatCard } from './ui/StatCard';
import { LoadingSkeleton, EmptyState, ErrorAlert } from './Common';

interface ChangePipelineScreenProps {
  selectedStore: string;
}

export const ChangePipelineScreen: React.FC<ChangePipelineScreenProps> = ({ selectedStore }) => {
  const queryClient = useQueryClient();

  const [page, setPage] = useState(1);
  const [inspectChange, setInspectChange] = useState<PriceChangeRecord | null>(null);
  const [copiedXml, setCopiedXml] = useState(false);

  // Fix & Resend Modal State
  const [fixingChange, setFixingChange] = useState<PriceChangeRecord | null>(null);
  const [fixedItems, setFixedItems] = useState<PriceChangeItemInput[]>([]);
  const [resendError, setResendError] = useState<string | null>(null);
  const [resendSuccess, setResendSuccess] = useState<string | null>(null);

  // Query Price Changes History with continuous live polling (every 3 seconds)
  const {
    data: changesData,
    isLoading,
    error,
    refetch,
    isFetching
  } = useQuery({
    queryKey: ['price-changes', selectedStore, page],
    queryFn: () => fetchPriceChanges({
      store_id: selectedStore || undefined,
      page,
      limit: 20,
    }),
    refetchInterval: 3000,
  });

  // Fix & Resend Mutation
  const resendMutation = useMutation({
    mutationFn: () => {
      if (!fixingChange) throw new Error('No change selected');
      return fixAndResendPriceChange(fixingChange.change_id, fixedItems);
    },
    onSuccess: (newRecord) => {
      setResendSuccess(`New corrected change emitted to inbox: ${newRecord.change_id} (Linked to parent ${newRecord.parent_change_id})`);
      setFixingChange(null);
      setFixedItems([]);
      queryClient.invalidateQueries({ queryKey: ['price-changes'] });
      setTimeout(() => setResendSuccess(null), 6000);
    },
    onError: (err: any) => {
      setResendError(err.message || 'Failed to resend corrected change');
    }
  });

  const handleOpenFix = (pc: PriceChangeRecord) => {
    setFixingChange(pc);
    setResendError(null);
    if (pc.payload && Array.isArray(pc.payload)) {
      setFixedItems(pc.payload.map((it: any) => ({
        action: it.action || 'update',
        code: it.code || it.item_code,
        variant: it.variant || it.variant_code || '000',
        description: it.description || '',
        price: it.price !== undefined ? it.price : 0,
        dept: it.dept || it.department_code,
        tax_group: it.tax_group || it.taxGroup,
        min_age: it.min_age || 0,
        unit: it.unit || 'EA',
        containers: it.containers || 1,
      })));
    } else {
      setFixedItems([]);
    }
  };

  const updateFixedItem = (index: number, field: string, val: any) => {
    setFixedItems((prev) => {
      const copy = [...prev];
      copy[index] = { ...copy[index], [field]: val };
      return copy;
    });
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedXml(true);
    setTimeout(() => setCopiedXml(false), 2000);
  };

  // KPI calculations
  const totalCount = changesData?.total || 0;
  const appliedCount = changesData?.items.filter(i => i.status === 'APPLIED').length || 0;
  const pendingCount = changesData?.items.filter(i => i.status === 'PENDING').length || 0;
  const rejectedCount = changesData?.items.filter(i => i.status === 'REJECTED' || i.status === 'PARTIAL').length || 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card>
        <div className="p-5 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-[var(--accent)]/10 text-[var(--accent)] border border-[var(--accent)]/20">
                <GitCommit className="w-4 h-4" />
              </span>
              <h2 className="text-lg font-semibold text-[var(--text-primary)] tracking-tight">
                Change Pipeline & Lifecycle Tracker
              </h2>
              <span className="text-xs px-2 py-0.5 rounded font-mono font-medium bg-[var(--surface-elevated)] text-[var(--text-secondary)] border border-[var(--border-subtle)]">
                {selectedStore}
              </span>
            </div>
            <p className="text-xs text-[var(--text-muted)] mt-1.5">
              Tracks in-flight change files written to <code>inbox/</code> and asynchronous responses from <code>outbox/ACK_*</code> and <code>REJ_*</code>.
            </p>
          </div>

          <button
            onClick={() => refetch()}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] text-xs font-medium rounded-lg border border-[var(--border-subtle)] transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin' : ''}`} />
            Refresh Pipeline
          </button>
        </div>
      </Card>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Total Changes"
          value={totalCount}
        />
        <StatCard
          label="Applied"
          value={appliedCount}
          tone="positive"
        />
        <StatCard
          label="Pending Sync"
          value={pendingCount}
          tone={pendingCount > 0 ? 'warning' : 'neutral'}
        />
        <StatCard
          label="Rejected / Partial"
          value={rejectedCount}
          tone={rejectedCount > 0 ? 'danger' : 'neutral'}
        />
      </div>

      {resendSuccess && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-xl flex items-center gap-3 text-emerald-400 text-xs font-medium">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>{resendSuccess}</span>
        </div>
      )}

      {/* Main Table */}
      <Card>
        {isLoading ? (
          <LoadingSkeleton rows={5} />
        ) : error ? (
          <div className="p-6">
            <ErrorAlert message="Failed to load change pipeline records" onRetry={() => refetch()} />
          </div>
        ) : !changesData || changesData.items.length === 0 ? (
          <EmptyState
            title="No change records logged"
            description="No price changes have been queued yet for this store. Submit changes from the Price List screen."
            icon={<GitCommit className="w-10 h-10 text-[var(--text-muted)] stroke-[1.5]" />}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-[var(--text-secondary)]">
              <thead className="bg-[var(--surface-elevated)] border-b border-[var(--border-subtle)] text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                <tr>
                  <th className="px-4 py-2.5">Change ID</th>
                  <th className="px-3 py-2.5">Store</th>
                  <th className="px-4 py-2.5 text-center">Status</th>
                  <th className="px-3 py-2.5 text-center">Items</th>
                  <th className="px-4 py-2.5">Submitted</th>
                  <th className="px-4 py-2.5">Resolved</th>
                  <th className="px-4 py-2.5">Hub Message / Reason</th>
                  <th className="px-4 py-2.5 text-center">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {changesData.items.map((pc) => {
                  const isPending = pc.status === 'PENDING';
                  const isApplied = pc.status === 'APPLIED';
                  const isRejected = pc.status === 'REJECTED';
                  const isPartial = pc.status === 'PARTIAL';

                  return (
                    <tr key={pc.change_id} className="hover:bg-[var(--surface-hover)] transition">
                      <td className="px-4 py-2.5">
                        <div className="font-mono font-semibold text-[var(--text-primary)]">
                          {pc.change_id}
                        </div>
                        {pc.parent_change_id && (
                          <div className="text-[10px] text-[var(--text-muted)] font-mono mt-0.5">
                            Resent from: {pc.parent_change_id}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">{pc.store_id}</td>
                      <td className="px-4 py-2.5 text-center">
                        {isPending && (
                          <Badge variant="warning" size="sm" dot>
                            PENDING
                          </Badge>
                        )}
                        {isApplied && (
                          <Badge variant="success" size="sm" dot>
                            APPLIED
                          </Badge>
                        )}
                        {isRejected && (
                          <Badge variant="danger" size="sm" dot>
                            REJECTED
                          </Badge>
                        )}
                        {isPartial && (
                          <Badge variant="warning" size="sm" dot>
                            PARTIAL
                          </Badge>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-center font-mono font-medium text-[var(--text-primary)]">
                        {pc.payload ? pc.payload.length : 0}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[var(--text-muted)] text-[11px]">
                        {new Date(pc.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                      </td>
                      <td className="px-4 py-2.5 font-mono text-[var(--text-muted)] text-[11px]">
                        {pc.resolved_at
                          ? new Date(pc.resolved_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
                          : <span className="text-[var(--text-muted)] italic">Awaiting ACK/REJ</span>}
                      </td>
                      <td className="px-4 py-2.5 text-xs">
                        {pc.rejection_reason ? (
                          <div className="text-rose-400 font-medium">
                            {pc.error_code && <span className="font-mono text-[10px] px-1 py-0.5 rounded bg-rose-500/10 border border-rose-500/20 mr-1.5">[{pc.error_code}]</span>}
                            {pc.rejection_reason}
                          </div>
                        ) : isApplied ? (
                          <span className="text-emerald-400 font-medium">Applied to hub catalog</span>
                        ) : (
                          <span className="text-[var(--text-muted)]">—</span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-center">
                        <div className="flex items-center justify-center gap-1.5">
                          <button
                            onClick={() => setInspectChange(pc)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] border border-[var(--border-subtle)] rounded-md transition"
                            title="Inspect XML payload"
                          >
                            <FileCode className="w-3 h-3" /> Inspect
                          </button>

                          {(isRejected || isPartial) && (
                            <button
                              onClick={() => handleOpenFix(pc)}
                              className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-500 rounded-md transition shadow-sm"
                            >
                              <Edit3 className="w-3 h-3" /> Fix & Resend
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        {changesData && changesData.pages > 1 && (
          <div className="p-3.5 border-t border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
            <div className="text-xs font-mono text-[var(--text-muted)]">
              Page {changesData.page} of {changesData.pages}
            </div>
            <div className="flex items-center gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="px-2.5 py-1 bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] disabled:opacity-40 transition"
              >
                Previous
              </button>
              <button
                disabled={page >= changesData.pages}
                onClick={() => setPage((p) => p + 1)}
                className="px-2.5 py-1 bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] disabled:opacity-40 transition"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </Card>

      {/* Inspect Modal */}
      {inspectChange && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[var(--surface-base)] rounded-xl max-w-xl w-full shadow-2xl border border-[var(--border-strong)] overflow-hidden my-8 animate-in fade-in zoom-in-95 duration-150">
            <div className="p-4 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
              <div>
                <h3 className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
                  <FileCode className="w-4 h-4 text-[var(--accent)]" />
                  Change File Payload Inspector
                </h3>
                <p className="font-mono text-xs text-[var(--text-muted)] mt-0.5">{inspectChange.change_id}</p>
              </div>
              <button onClick={() => setInspectChange(null)} className="text-[var(--text-muted)] hover:text-[var(--text-primary)]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-4">
              <div>
                <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1.5">
                  Status Details
                </label>
                <div className="p-3 bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-lg text-xs space-y-1 font-mono">
                  <div><strong className="text-[var(--text-secondary)]">Status:</strong> {inspectChange.status}</div>
                  <div><strong className="text-[var(--text-secondary)]">Store:</strong> {inspectChange.store_id}</div>
                  <div><strong className="text-[var(--text-secondary)]">Sent Path:</strong> <span className="text-[var(--text-muted)] text-[11px]">{inspectChange.sent_file_path || 'None'}</span></div>
                  {inspectChange.rejection_reason && (
                    <div className="text-rose-400"><strong>Rejection:</strong> [{inspectChange.error_code}] {inspectChange.rejection_reason}</div>
                  )}
                </div>
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                    Generated XML (Spec §7 Layout)
                  </label>
                  {inspectChange.raw_xml && (
                    <button
                      onClick={() => copyToClipboard(inspectChange.raw_xml!)}
                      className="inline-flex items-center gap-1 text-[11px] font-mono text-[var(--accent)] hover:underline"
                    >
                      {copiedXml ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                      {copiedXml ? 'Copied' : 'Copy XML'}
                    </button>
                  )}
                </div>
                <pre className="p-3 bg-[var(--surface-elevated)] text-emerald-600 dark:text-emerald-400 font-mono text-xs rounded-lg border border-[var(--border-subtle)] overflow-x-auto max-h-60">
                  {inspectChange.raw_xml || 'No raw XML stored'}
                </pre>
              </div>

              <div className="pt-2 border-t border-[var(--border-subtle)] flex justify-end">
                <button
                  onClick={() => setInspectChange(null)}
                  className="px-3.5 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Fix & Resend Modal */}
      {fixingChange && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[var(--surface-base)] rounded-xl max-w-2xl w-full shadow-2xl border border-[var(--border-strong)] overflow-hidden my-8 animate-in fade-in zoom-in-95 duration-150">
            <div className="p-4 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
              <div>
                <h3 className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
                  <Edit3 className="w-4 h-4 text-rose-500" />
                  Fix & Resend Rejected Change
                </h3>
                <p className="font-mono text-xs text-[var(--text-muted)] mt-0.5">
                  Resolving {fixingChange.change_id} (Reason: {fixingChange.rejection_reason})
                </p>
              </div>
              <button onClick={() => setFixingChange(null)} className="text-[var(--text-muted)] hover:text-[var(--text-primary)]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-4">
              {resendError && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-medium flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                  <span>{resendError}</span>
                </div>
              )}

              <p className="text-xs text-[var(--text-muted)]">
                The hub simulator rejected this change batch. Correct the invalid fields below. On submission, the platform will generate a new linked revision (e.g. <code>{fixingChange.change_id}-R1</code>) and submit it to <code>data_package/inbox/</code>.
              </p>

              <div className="space-y-3 max-h-72 overflow-y-auto">
                {fixedItems.map((it, idx) => (
                  <div key={idx} className="p-3 bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-lg text-xs space-y-2">
                    <div className="flex items-center justify-between font-mono font-semibold text-[var(--text-primary)]">
                      <span>Item: {it.code} (var: {it.variant})</span>
                      <span className="text-[10px] text-[var(--text-muted)] uppercase">{it.action}</span>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                      <div>
                        <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Description</label>
                        <input
                          type="text"
                          value={it.description || ''}
                          onChange={(e) => updateFixedItem(idx, 'description', e.target.value)}
                          className="w-full px-2 py-1 text-xs rounded border border-[var(--border-subtle)] bg-[var(--surface-base)] text-[var(--text-primary)]"
                        />
                      </div>
                      <div>
                        <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Price ($)</label>
                        <input
                          type="number"
                          step="0.01"
                          value={it.price}
                          onChange={(e) => updateFixedItem(idx, 'price', parseFloat(e.target.value) || 0)}
                          className="w-full px-2 py-1 text-xs rounded border border-[var(--border-subtle)] bg-[var(--surface-base)] text-[var(--text-primary)] font-mono"
                        />
                      </div>
                      <div>
                        <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Department</label>
                        <input
                          type="text"
                          value={it.dept || ''}
                          onChange={(e) => updateFixedItem(idx, 'dept', e.target.value)}
                          className="w-full px-2 py-1 text-xs rounded border border-[var(--border-subtle)] bg-[var(--surface-base)] text-[var(--text-primary)] font-mono"
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="pt-3 border-t border-[var(--border-subtle)] flex items-center justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setFixingChange(null)}
                  className="px-3.5 py-1.5 text-xs font-medium text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={resendMutation.isPending}
                  onClick={() => resendMutation.mutate()}
                  className="px-4 py-1.5 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-500 rounded-lg shadow-sm transition disabled:opacity-50"
                >
                  {resendMutation.isPending ? 'Resending...' : 'Resend Corrected Change'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
