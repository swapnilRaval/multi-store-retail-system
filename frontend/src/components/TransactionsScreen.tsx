import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Search, Filter, ChevronLeft, ChevronRight, AlertTriangle, Receipt, RotateCcw } from 'lucide-react';
import { searchTransactions } from '../api/client';
import { Store } from '../types';
import { Card } from './ui/Card';
import { Badge } from './ui/Badge';
import { LoadingSkeleton, EmptyState, ErrorAlert } from './Common';

interface TransactionsScreenProps {
  stores: Store[];
  selectedStore: string;
  onSelectTransaction: (id: number) => void;
}

export const TransactionsScreen: React.FC<TransactionsScreenProps> = ({
  stores,
  selectedStore,
  onSelectTransaction,
}) => {
  const [storeId, setStoreId] = useState(selectedStore);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [departmentCode, setDepartmentCode] = useState('');
  const [tenderType, setTenderType] = useState('');
  const [eventType, setEventType] = useState('');
  const [isFlagged, setIsFlagged] = useState(false);
  const [page, setPage] = useState(1);
  const limit = 20;

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['transactions-search', storeId, dateFrom, dateTo, departmentCode, tenderType, eventType, isFlagged, page],
    queryFn: () =>
      searchTransactions({
        store_id: storeId || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        department_code: departmentCode || undefined,
        tender_type: tenderType || undefined,
        event_type: eventType || undefined,
        is_flagged: isFlagged ? true : undefined,
        page,
        limit,
      }),
  });

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const pages = data?.pages ?? 1;

  const resetFilters = () => {
    setStoreId(selectedStore);
    setDateFrom('');
    setDateTo('');
    setDepartmentCode('');
    setTenderType('');
    setEventType('');
    setIsFlagged(false);
    setPage(1);
  };

  return (
    <div className="space-y-4">
      {/* Filters Bar */}
      <Card>
        <div className="p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Filter className="w-3.5 h-3.5 text-[var(--accent)]" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Filter Audit Transactions
              </h3>
            </div>
            <button
              onClick={resetFilters}
              className="inline-flex items-center gap-1 text-[11px] font-mono text-[var(--text-muted)] hover:text-[var(--text-primary)] transition"
            >
              <RotateCcw className="w-3 h-3" />
              Reset Filters
            </button>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
            <div>
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Store</label>
              <select
                value={storeId}
                onChange={(e) => {
                  setStoreId(e.target.value);
                  setPage(1);
                }}
                className="w-full bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md p-1.5 font-medium text-[var(--text-primary)] text-xs focus:outline-none focus:border-[var(--accent)]"
              >
                <option value="">All Stores</option>
                {stores.map((s) => (
                  <option key={s.store_id} value={s.store_id}>
                    {s.store_id} - {s.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Date From</label>
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setDateFrom(e.target.value);
                  setPage(1);
                }}
                className="w-full bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md p-1.5 font-mono text-[var(--text-primary)] text-xs focus:outline-none focus:border-[var(--accent)]"
              />
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Date To</label>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => {
                  setDateTo(e.target.value);
                  setPage(1);
                }}
                className="w-full bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md p-1.5 font-mono text-[var(--text-primary)] text-xs focus:outline-none focus:border-[var(--accent)]"
              />
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Event Type</label>
              <select
                value={eventType}
                onChange={(e) => {
                  setEventType(e.target.value);
                  setPage(1);
                }}
                className="w-full bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md p-1.5 font-medium text-[var(--text-primary)] text-xs focus:outline-none focus:border-[var(--accent)]"
              >
                <option value="">All Types</option>
                <option value="SALE">SALE</option>
                <option value="REFUND">REFUND</option>
                <option value="VOID">VOID / CANCEL</option>
                <option value="CASH_DROP">CASH DROP</option>
                <option value="NO_SALE">NO SALE</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Tender Type</label>
              <select
                value={tenderType}
                onChange={(e) => {
                  setTenderType(e.target.value);
                  setPage(1);
                }}
                className="w-full bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md p-1.5 font-medium text-[var(--text-primary)] text-xs focus:outline-none focus:border-[var(--accent)]"
              >
                <option value="">All Tenders</option>
                <option value="CASH">CASH</option>
                <option value="CREDIT">CREDIT</option>
                <option value="DEBIT">DEBIT</option>
                <option value="GIFT_CARD">GIFT CARD</option>
                <option value="HOUSE_ACCOUNT">HOUSE ACCOUNT</option>
              </select>
            </div>

            <div>
              <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] mb-1">Audit Flags</label>
              <label className="flex items-center gap-2 p-1.5 bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={isFlagged}
                  onChange={(e) => {
                    setIsFlagged(e.target.checked);
                    setPage(1);
                  }}
                  className="rounded border-[var(--border-subtle)] text-[var(--accent)] focus:ring-[var(--accent)] bg-[var(--surface-base)]"
                />
                <span className="text-xs text-[var(--text-secondary)] font-medium">Flagged Only</span>
              </label>
            </div>
          </div>
        </div>
      </Card>

      {/* Main Table */}
      <Card>
        {isLoading ? (
          <LoadingSkeleton rows={10} />
        ) : error ? (
          <div className="p-6">
            <ErrorAlert message="Failed to load transactions log" onRetry={() => refetch()} />
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title="No transactions found"
            description="No transactions match your search filter criteria. Try adjusting the date range or event type."
            icon={<Receipt className="w-10 h-10 text-[var(--text-muted)] stroke-[1.5]" />}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-[var(--text-secondary)]">
              <thead className="bg-[var(--surface-elevated)] border-b border-[var(--border-subtle)] text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                <tr>
                  <th className="px-4 py-2.5">Seq #</th>
                  <th className="px-3 py-2.5">Store</th>
                  <th className="px-3 py-2.5">Date</th>
                  <th className="px-3 py-2.5">Time</th>
                  <th className="px-3 py-2.5">Type</th>
                  <th className="px-3 py-2.5">Status</th>
                  <th className="px-3 py-2.5">Device</th>
                  <th className="px-3 py-2.5">Staff</th>
                  <th className="px-4 py-2.5 text-right">Net Sales</th>
                  <th className="px-4 py-2.5 text-right">Grand Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {items.map((tx) => (
                  <tr
                    key={tx.id}
                    onClick={() => onSelectTransaction(tx.id)}
                    className="hover:bg-[var(--surface-hover)] cursor-pointer transition"
                  >
                    <td className="px-4 py-2.5 font-mono font-medium text-[var(--accent)] hover:underline">
                      #{tx.sequence_no}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">{tx.store_id}</td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">{tx.business_date}</td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">
                      {new Date(tx.started_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                    </td>
                    <td className="px-3 py-2.5">
                      <span className="font-mono text-[10px] font-medium text-[var(--text-secondary)]">
                        {tx.type}
                      </span>
                    </td>
                    <td className="px-3 py-2.5">
                      {tx.status === 'COMPLETED' ? (
                        <Badge variant="success" size="sm">
                          COMPLETED
                        </Badge>
                      ) : tx.status === 'CANCELLED' || tx.status === 'VOIDED' ? (
                        <Badge variant="neutral" size="sm">
                          {tx.status}
                        </Badge>
                      ) : (
                        <Badge variant="warning" size="sm">
                          {tx.status}
                        </Badge>
                      )}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">{tx.device_id}</td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">{tx.staff_id}</td>
                    <td className="px-4 py-2.5 text-right font-mono font-medium text-[var(--text-secondary)]">
                      ${tx.net_sales}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono font-semibold text-[var(--text-primary)]">
                      ${tx.grand_total}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        {total > limit && (
          <div className="p-3.5 border-t border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
            <div className="text-xs font-mono text-[var(--text-muted)]">
              Showing {(page - 1) * limit + 1}–{Math.min(page * limit, total)} of {total} transactions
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
                disabled={page >= pages}
                onClick={() => setPage((p) => p + 1)}
                className="px-2.5 py-1 bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] disabled:opacity-40 transition"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
};
