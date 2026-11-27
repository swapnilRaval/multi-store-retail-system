import React from 'react';
import { DollarSign, ShoppingBag, UserCheck, Smartphone, Gift, AlertCircle, ShoppingCart } from 'lucide-react';
import { HeadlineFigures } from '../types';
import { StatCard } from './ui/StatCard';

interface HeadlineCardsProps {
  data?: HeadlineFigures;
  isLoading: boolean;
}

export const HeadlineCards: React.FC<HeadlineCardsProps> = ({ data, isLoading }) => {
  if (isLoading && !data) {
    return (
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="bg-[var(--surface-base)] p-4 rounded-lg border border-[var(--border-subtle)] animate-pulse h-24" />
        ))}
      </div>
    );
  }

  const cards = [
    {
      label: 'Net Sales',
      value: data?.total_sales ?? '0.00',
      prefix: '$',
      subtitle: 'Completed items - refunds',
      icon: <DollarSign className="w-4 h-4 text-emerald-400" />,
    },
    {
      label: 'Counter Sales',
      value: data?.counter_sales ?? '0.00',
      prefix: '$',
      subtitle: 'Cashier lanes (R1, R2)',
      icon: <UserCheck className="w-4 h-4 text-indigo-400" />,
    },
    {
      label: 'Self-Checkout',
      value: data?.self_checkout_sales ?? '0.00',
      prefix: '$',
      subtitle: 'Express kiosks (K1, K2)',
      icon: <Smartphone className="w-4 h-4 text-indigo-400" />,
    },
    {
      label: 'Visits',
      value: data?.transaction_count?.toLocaleString() ?? '0',
      subtitle: 'Completed transactions',
      icon: <ShoppingCart className="w-4 h-4 text-slate-400" />,
    },
    {
      label: 'Average Basket',
      value: data?.average_basket ?? '0.00',
      prefix: '$',
      subtitle: 'Net sales / visit count',
      icon: <ShoppingBag className="w-4 h-4 text-amber-400" />,
    },
    {
      label: 'Gift Card Loads',
      value: data?.gift_card_loads ?? '0.00',
      prefix: '$',
      subtitle: 'Tender load (non-sale)',
      icon: <Gift className="w-4 h-4 text-indigo-400" />,
    },
  ];

  return (
    <div className="space-y-3">
      {/* Flagged Records Review Alert Banner */}
      {data && data.flagged_count > 0 && (
        <div className="flex items-center gap-2.5 px-4 py-2.5 bg-amber-500/10 border border-amber-500/25 text-amber-600 dark:text-amber-300 rounded-lg text-xs">
          <AlertCircle className="w-4 h-4 text-amber-500 dark:text-amber-400 flex-shrink-0" />
          <span>
            <strong>Audit Note:</strong> Includes <strong>{data.flagged_count}</strong> flagged records requiring review (unknown master references, unusual register events).
          </span>
        </div>
      )}

      {/* Headline Metric Cards Grid */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 sm:gap-4">
        {cards.map((c, i) => (
          <StatCard
            key={i}
            label={c.label}
            value={c.value}
            prefix={c.prefix}
            subtitle={c.subtitle}
            icon={c.icon}
          />
        ))}
      </div>
    </div>
  );
};
