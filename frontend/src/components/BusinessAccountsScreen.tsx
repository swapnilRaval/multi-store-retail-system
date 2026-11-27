import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Building2, CreditCard, Calendar, FileText, AlertCircle, ArrowUpRight, DollarSign, CheckCircle2, ShieldAlert } from 'lucide-react';
import { fetchBusinessAccounts, fetchBusinessAccountStatement } from '../api/client';
import { BusinessAccountItem } from '../types';
import { Card } from './ui/Card';
import { Badge } from './ui/Badge';
import { StatCard } from './ui/StatCard';
import { LoadingSkeleton, EmptyState, ErrorAlert } from './Common';

export const BusinessAccountsScreen: React.FC = () => {
  const [selectedAccountId, setSelectedAccountId] = useState<string>('');
  const [selectedYear, setSelectedYear] = useState<number>(2026);
  const [selectedMonth, setSelectedMonth] = useState<number>(10);

  // 1. Fetch Accounts List
  const {
    data: accounts = [],
    isLoading: accountsLoading,
    error: accountsError,
    refetch: refetchAccounts
  } = useQuery({
    queryKey: ['business-accounts'],
    queryFn: fetchBusinessAccounts,
  });

  // Default to first account when loaded
  React.useEffect(() => {
    if (accounts.length > 0 && !selectedAccountId) {
      setSelectedAccountId(accounts[0].account_id);
    }
  }, [accounts, selectedAccountId]);

  // 2. Fetch Statement for Selected Account
  const {
    data: statement,
    isLoading: stmtLoading,
    error: stmtError,
    refetch: refetchStmt
  } = useQuery({
    queryKey: ['business-statement', selectedAccountId, selectedYear, selectedMonth],
    queryFn: () => fetchBusinessAccountStatement(selectedAccountId, selectedYear, selectedMonth),
    enabled: !!selectedAccountId,
  });

  const selectedAccount = accounts.find((a) => a.account_id === selectedAccountId);

  return (
    <div className="space-y-6">
      {/* Header */}
      <Card>
        <div className="p-5 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-[var(--accent)]/10 text-[var(--accent)] border border-[var(--accent)]/20">
                <Building2 className="w-4 h-4" />
              </span>
              <h2 className="text-lg font-semibold text-[var(--text-primary)] tracking-tight">
                Business Accounts & Monthly Statements
              </h2>
              <Badge variant="neutral" size="sm">
                Spec §7.1 Read-Only
              </Badge>
            </div>
            <p className="text-xs text-[var(--text-muted)] mt-1.5">
              House accounts receivable, monthly statement computation, and audit transaction ledger.
            </p>
          </div>

          <div className="flex items-center gap-2 px-3 py-1.5 bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-lg text-xs font-mono text-[var(--text-secondary)]">
            <CreditCard className="w-3.5 h-3.5 text-[var(--accent)]" />
            <span>Terminal-Managed (Error E410)</span>
          </div>
        </div>
      </Card>

      {/* Compliance / Specification Warning Banner */}
      <div className="bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-xl p-4 text-xs text-[var(--text-muted)] flex items-start gap-3">
        <ShieldAlert className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-semibold text-[var(--text-secondary)]">In-Store Hub Protocol Rule (Spec §7.1, Error E410):</p>
          <p className="leading-relaxed">
            Per spec: <em>"Account, staff, device and department maintenance is not accepted through files. Business accounts are created and edited at the hub terminal only (Error E410)."</em> The platform enforces this constraint by not emitting unauthorized file-based writes to <code>inbox/</code>. All statements and balances are computed from in-store POS tender transactions with strict <code>Decimal</code> arithmetic.
          </p>
        </div>
      </div>

      {/* Grid: Left Column Accounts List / Right Column Statement */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Accounts Overview */}
        <Card className="flex flex-col">
          <div className="p-3.5 border-b border-[var(--border-subtle)] bg-[var(--surface-elevated)] flex items-center justify-between">
            <h3 className="text-xs font-semibold text-[var(--text-primary)] flex items-center gap-2">
              <Building2 className="w-3.5 h-3.5 text-[var(--accent)]" />
              Registered Accounts ({accounts.length})
            </h3>
          </div>

          {accountsLoading ? (
            <LoadingSkeleton rows={5} />
          ) : accountsError ? (
            <div className="p-4">
              <ErrorAlert message="Failed to load accounts" onRetry={() => refetchAccounts()} />
            </div>
          ) : (
            <div className="divide-y divide-[var(--border-subtle)] overflow-y-auto max-h-[600px]">
              {accounts.map((acct) => {
                const isSelected = acct.account_id === selectedAccountId;
                const isOverLimit = parseFloat(acct.available_credit) < 0;

                return (
                  <button
                    key={acct.account_id}
                    onClick={() => setSelectedAccountId(acct.account_id)}
                    className={`w-full text-left p-3.5 transition flex flex-col gap-1.5 ${
                      isSelected
                        ? 'bg-[var(--accent)]/10 border-l-2 border-[var(--accent)]'
                        : 'hover:bg-[var(--surface-hover)]'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs font-semibold text-[var(--text-primary)]">{acct.account_id}</span>
                      <Badge variant={acct.status === 'ACTIVE' ? 'success' : 'danger'} size="sm">
                        {acct.status}
                      </Badge>
                    </div>

                    <div className="text-xs font-medium text-[var(--text-secondary)] truncate">
                      {acct.business_name}
                    </div>

                    <div className="flex items-center justify-between text-[11px] font-mono text-[var(--text-muted)] pt-0.5">
                      <span>Limit: ${acct.credit_limit}</span>
                      <span className={isOverLimit ? 'text-rose-400 font-semibold' : 'text-[var(--text-primary)] font-semibold'}>
                        Bal: ${acct.current_balance}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </Card>

        {/* Right: Statement Details */}
        <div className="lg:col-span-2 space-y-5">
          {/* Statement Controls */}
          <Card>
            <div className="p-3.5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <Calendar className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                <span className="text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">Statement Period:</span>
                <select
                  value={selectedMonth}
                  onChange={(e) => setSelectedMonth(parseInt(e.target.value))}
                  className="px-2 py-1 text-xs font-semibold border border-[var(--border-subtle)] rounded bg-[var(--surface-elevated)] text-[var(--text-primary)]"
                >
                  <option value={9}>September (09)</option>
                  <option value={10}>October (10)</option>
                  <option value={11}>November (11)</option>
                  <option value={12}>December (12)</option>
                </select>

                <select
                  value={selectedYear}
                  onChange={(e) => setSelectedYear(parseInt(e.target.value))}
                  className="px-2 py-1 text-xs font-semibold border border-[var(--border-subtle)] rounded bg-[var(--surface-elevated)] text-[var(--text-primary)]"
                >
                  <option value={2026}>2026</option>
                  <option value={2025}>2025</option>
                </select>
              </div>

              {selectedAccount && (
                <div className="text-[11px] text-[var(--text-muted)]">
                  Terms: <span className="font-semibold text-[var(--text-primary)]">{selectedAccount.terms}</span> • Home Store: <span className="font-semibold text-[var(--text-primary)]">{selectedAccount.home_store || 'All'}</span>
                </div>
              )}
            </div>
          </Card>

          {stmtLoading ? (
            <LoadingSkeleton rows={4} />
          ) : stmtError ? (
            <ErrorAlert message="Failed to load statement for this period" onRetry={() => refetchStmt()} />
          ) : !statement ? (
            <EmptyState
              title="No Statement Available"
              description="Select an account to view monthly statement breakdown."
              icon={<FileText className="w-10 h-10 text-[var(--text-muted)] stroke-[1.5]" />}
            />
          ) : (
            <div className="space-y-5">
              {/* Headline Figures */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <StatCard
                  label="Opening Balance"
                  value={statement.opening_balance}
                  prefix="$"
                />
                <StatCard
                  label={`Charges (${statement.charges.length})`}
                  value={statement.total_charges}
                  prefix="+$"
                  tone="positive"
                />
                <StatCard
                  label="Payments"
                  value={statement.total_payments}
                  prefix="-$"
                />
                <StatCard
                  label="Closing Balance"
                  value={statement.closing_balance}
                  prefix="$"
                  tone="accent"
                />
              </div>

              {/* Credit Limit & Utilization */}
              <Card>
                <div className="p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                  <div>
                    <h4 className="text-xs font-semibold text-[var(--text-primary)]">
                      Credit Utilization • Limit: ${statement.credit_limit}
                    </h4>
                    <p className="text-[11px] text-[var(--text-muted)] mt-0.5">
                      Available Credit Remaining: <span className="font-mono font-semibold text-[var(--text-primary)]">${statement.available_credit}</span>
                    </p>
                  </div>

                  <div className="w-full sm:w-48 bg-[var(--surface-elevated)] rounded-full h-2.5 overflow-hidden border border-[var(--border-subtle)]">
                    <div
                      className={`h-full ${parseFloat(statement.available_credit) >= 0 ? 'bg-[var(--accent)]' : 'bg-rose-500'}`}
                      style={{
                        width: `${Math.min(100, Math.max(0, (parseFloat(statement.closing_balance) / (parseFloat(statement.credit_limit) || 1)) * 100))}%`
                      }}
                    />
                  </div>
                </div>
              </Card>

              {/* Itemized Charges Table */}
              <Card>
                <div className="p-3.5 border-b border-[var(--border-subtle)] bg-[var(--surface-elevated)] flex items-center justify-between">
                  <h4 className="text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                    Itemized Activity ({statement.charges.length} Transactions)
                  </h4>
                  <span className="text-[11px] font-mono text-[var(--text-muted)]">
                    Exact Decimal Audit Trail
                  </span>
                </div>

                {statement.charges.length === 0 ? (
                  <div className="p-8 text-center text-xs text-[var(--text-muted)]">
                    No account charges recorded for this period.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs text-[var(--text-secondary)]">
                      <thead className="bg-[var(--surface-elevated)] border-b border-[var(--border-subtle)] text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                        <tr>
                          <th className="px-4 py-2.5">Date</th>
                          <th className="px-4 py-2.5">Seq No</th>
                          <th className="px-4 py-2.5">Store</th>
                          <th className="px-4 py-2.5">Device</th>
                          <th className="px-4 py-2.5 text-right">Amount</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[var(--border-subtle)] font-mono text-xs">
                        {statement.charges.map((chg) => (
                          <tr key={chg.transaction_id} className="hover:bg-[var(--surface-hover)] transition">
                            <td className="px-4 py-2.5 text-[var(--text-primary)]">{chg.business_date}</td>
                            <td className="px-4 py-2.5 text-[var(--accent)] font-medium">#{chg.sequence_no}</td>
                            <td className="px-4 py-2.5 text-[var(--text-muted)]">{chg.store_id}</td>
                            <td className="px-4 py-2.5 text-[var(--text-muted)]">{chg.device_id}</td>
                            <td className="px-4 py-2.5 text-right font-semibold text-emerald-400">
                              +${chg.amount}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </Card>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
