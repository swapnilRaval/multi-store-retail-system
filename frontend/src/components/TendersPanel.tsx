import React from 'react';
import { CreditCard, Wallet, Banknote, Gift, Building2, HelpCircle } from 'lucide-react';
import { TenderBreakdownItem } from '../types';
import { Card, CardHeader, CardContent } from './ui/Card';
import { EmptyState, LoadingSkeleton } from './Common';

interface TendersPanelProps {
  data?: TenderBreakdownItem[];
  isLoading: boolean;
}

const getTenderIcon = (type: string) => {
  switch (type.toUpperCase()) {
    case 'CASH':
      return <Banknote className="w-3.5 h-3.5 text-emerald-400" />;
    case 'CARD':
      return <CreditCard className="w-3.5 h-3.5 text-indigo-400" />;
    case 'MOBILE':
      return <Wallet className="w-3.5 h-3.5 text-purple-400" />;
    case 'GIFT':
      return <Gift className="w-3.5 h-3.5 text-amber-400" />;
    case 'ACCOUNT':
      return <Building2 className="w-3.5 h-3.5 text-blue-400" />;
    default:
      return <HelpCircle className="w-3.5 h-3.5 text-slate-400" />;
  }
};

export const TendersPanel: React.FC<TendersPanelProps> = ({ data, isLoading }) => {
  if (isLoading && !data) {
    return (
      <Card className="p-5">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)] mb-4">Payment Methods</h3>
        <LoadingSkeleton rows={4} height="h-8" />
      </Card>
    );
  }

  const items = data ?? [];

  return (
    <Card className="flex flex-col justify-between h-full">
      <CardHeader
        title={
          <div className="flex items-center gap-2">
            <CreditCard className="w-4 h-4 text-indigo-400" />
            <span>Tender Settlements</span>
          </div>
        }
        description="Share of total settled payments"
      />

      <CardContent>
        {items.length === 0 ? (
          <EmptyState
            title="No Tenders Recorded"
            description="No tender settlement records for this business date."
          />
        ) : (
          <div className="space-y-3.5">
            {items.map((t) => {
              const pct = parseFloat(t.percentage);
              return (
                <div key={t.tender_type} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <div className="p-1 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
                        {getTenderIcon(t.tender_type)}
                      </div>
                      <span className="font-medium text-[var(--text-primary)]">{t.tender_type}</span>
                      <span className="text-[var(--text-muted)] font-mono text-[11px]">({t.transaction_count} txs)</span>
                    </div>
                    <div className="flex items-center gap-2 font-mono">
                      <span className="text-[var(--text-primary)] font-semibold">${t.total_amount}</span>
                      <span className="text-[var(--text-secondary)] text-[11px] w-12 text-right">{t.percentage}%</span>
                    </div>
                  </div>
                  {/* Subtle progress track */}
                  <div className="w-full bg-[var(--border-subtle)] rounded-full h-1.5 overflow-hidden">
                    <div
                      className="bg-[var(--accent)] h-1.5 rounded-full transition-all duration-300"
                      style={{ width: `${Math.min(pct, 100)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
