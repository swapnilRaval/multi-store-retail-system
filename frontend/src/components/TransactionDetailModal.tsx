import React from 'react';
import { X, AlertTriangle, FileText, CheckCircle2, DollarSign, Layers } from 'lucide-react';
import { TransactionDetailResponse } from '../types';
import { Badge } from './ui/Badge';

interface TransactionDetailModalProps {
  transaction: TransactionDetailResponse | null;
  onClose: () => void;
}

export const TransactionDetailModal: React.FC<TransactionDetailModalProps> = ({ transaction, onClose }) => {
  if (!transaction) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-[var(--surface-base)] rounded-xl shadow-2xl max-w-2xl w-full overflow-hidden border border-[var(--border-strong)] animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-[var(--border-subtle)] bg-[var(--surface-elevated)]">
          <div className="flex items-center gap-2.5">
            <span className="p-1 rounded bg-[var(--accent)]/10 text-[var(--accent)]">
              <FileText className="w-4 h-4" />
            </span>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-semibold text-[var(--text-primary)]">
                  Transaction #{transaction.sequence_no}
                </h3>
                <Badge variant={transaction.status === 'COMPLETED' ? 'success' : 'neutral'} size="sm" mono>
                  {transaction.status}
                </Badge>
                <span className="font-mono text-[10px] text-[var(--text-muted)] uppercase">
                  {transaction.type}
                </span>
              </div>
              <p className="text-[11px] font-mono text-[var(--text-muted)] mt-0.5">
                Store {transaction.store_id} • Business Date: {transaction.business_date} • Batch #{transaction.batch_seq}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-[var(--text-muted)] hover:text-[var(--text-primary)] transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content Body */}
        <div className="p-5 space-y-4 max-h-[80vh] overflow-y-auto text-xs">
          {/* Flag Notice */}
          {transaction.is_flagged_for_review && (
            <div className="p-3 bg-amber-500/10 border border-amber-500/20 rounded-lg flex items-start gap-2.5 text-amber-300 text-xs">
              <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
              <div>
                <strong>Flagged for Review:</strong> {transaction.flag_reason || 'Unknown master reference'}
              </div>
            </div>
          )}

          {/* Metadata Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 bg-[var(--surface-elevated)] p-3 rounded-lg border border-[var(--border-subtle)]">
            <div>
              <span className="text-[10px] uppercase font-semibold text-[var(--text-muted)] block">Device</span>
              <span className="font-mono font-medium text-[var(--text-primary)]">{transaction.device_id} ({transaction.device_type || 'POS'})</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-semibold text-[var(--text-muted)] block">Staff</span>
              <span className="font-mono font-medium text-[var(--text-primary)]">{transaction.staff_name || `Staff ${transaction.staff_id}`}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-semibold text-[var(--text-muted)] block">Shift</span>
              <span className="font-mono font-medium text-[var(--text-primary)]">Shift {transaction.shift_no}</span>
            </div>
            <div>
              <span className="text-[10px] uppercase font-semibold text-[var(--text-muted)] block">Timestamp</span>
              <span className="font-mono font-medium text-[var(--text-primary)]">
                {new Date(transaction.started_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
              </span>
            </div>
          </div>

          {/* Line Items Table */}
          <div>
            <h4 className="text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1.5">
              Line Items ({transaction.lines.length})
            </h4>
            {transaction.lines.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] italic">No line items (drawer action or cancellation)</p>
            ) : (
              <div className="border border-[var(--border-subtle)] rounded-lg overflow-hidden">
                <table className="w-full text-left text-xs text-[var(--text-secondary)]">
                  <thead className="bg-[var(--surface-elevated)] text-[var(--text-muted)] font-semibold border-b border-[var(--border-subtle)] text-[10px] uppercase tracking-wider">
                    <tr>
                      <th className="py-2 px-3">#</th>
                      <th className="py-2 px-3">Item / Description</th>
                      <th className="py-2 px-3 text-center">Tax</th>
                      <th className="py-2 px-3 text-right">Qty</th>
                      <th className="py-2 px-3 text-right">Unit Price</th>
                      <th className="py-2 px-3 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] font-mono text-xs">
                    {transaction.lines.map((l) => (
                      <tr key={l.line_no} className={l.is_voided ? 'bg-rose-500/5 text-[var(--text-muted)] line-through' : 'hover:bg-[var(--surface-hover)]'}>
                        <td className="py-2 px-3 text-[var(--text-muted)]">{l.line_no}</td>
                        <td className="py-2 px-3 text-[var(--text-primary)] font-sans">
                          {l.description || l.item_code || l.line_type}
                        </td>
                        <td className="py-2 px-3 text-center">
                          <span className="px-1.5 py-0.5 rounded text-[10px] bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
                            {l.tax_group || 'T0'}
                          </span>
                        </td>
                        <td className="py-2 px-3 text-right">{l.quantity}</td>
                        <td className="py-2 px-3 text-right">${l.unit_price}</td>
                        <td className="py-2 px-3 text-right font-semibold text-[var(--text-primary)]">
                          ${l.extended_amount}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Tenders & Financial Summary */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
            <div>
              <h4 className="text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1.5">
                Tender Payments
              </h4>
              <div className="border border-[var(--border-subtle)] rounded-lg divide-y divide-[var(--border-subtle)]">
                {transaction.tenders.map((t, idx) => (
                  <div key={idx} className="p-2.5 flex items-center justify-between text-xs">
                    <span className="font-mono text-[var(--text-secondary)]">{t.tender_type}</span>
                    <span className="font-mono font-semibold text-[var(--text-primary)]">${t.amount}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2 bg-[var(--surface-elevated)] p-3 rounded-lg border border-[var(--border-subtle)] text-xs">
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--text-muted)]">Net Sales:</span>
                <span className="font-mono font-medium text-[var(--text-primary)]">${transaction.net_sales}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                <span className="text-[var(--text-muted)]">Tax Total:</span>
                <span className="font-mono font-medium text-[var(--text-primary)]">${transaction.tax_total}</span>
              </div>
              {parseFloat(transaction.gift_card_loads || '0') > 0 && (
                <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                  <span className="text-[var(--text-muted)]">Gift Card Loads:</span>
                  <span className="font-mono font-medium text-[var(--text-primary)]">${transaction.gift_card_loads}</span>
                </div>
              )}
              <div className="flex justify-between pt-1 text-sm font-bold">
                <span className="text-[var(--text-primary)]">Grand Total:</span>
                <span className="font-mono text-[var(--accent)]">${transaction.grand_total}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-[var(--border-subtle)] bg-[var(--surface-elevated)] flex justify-end">
          <button
            onClick={onClose}
            className="px-3.5 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] rounded-md transition"
          >
            Close Receipt
          </button>
        </div>
      </div>
    </div>
  );
};
