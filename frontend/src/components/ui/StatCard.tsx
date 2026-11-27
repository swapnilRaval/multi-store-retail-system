import React from 'react';
import { Card } from './Card';
import { ArrowUpRight, ArrowDownRight } from 'lucide-react';

export interface StatCardProps {
  label: string;
  value: string | number;
  delta?: {
    value: string | number;
    isPositive?: boolean;
    period?: string;
  };
  subtitle?: string;
  prefix?: string;
  suffix?: string;
  icon?: React.ReactNode;
  className?: string;
  tone?: 'positive' | 'warning' | 'danger' | 'neutral' | 'accent';
}

const toneStyles: Record<string, string> = {
  positive: 'text-emerald-500',
  warning: 'text-amber-500',
  danger: 'text-rose-500',
  accent: 'text-[var(--accent)]',
  neutral: 'text-[var(--text-primary)]',
};

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  delta,
  subtitle,
  prefix,
  suffix,
  icon,
  className = '',
  tone = 'neutral',
}) => {
  return (
    <Card className={`p-4 sm:p-5 flex flex-col justify-between ${className}`}>
      <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
        <span className="font-medium uppercase tracking-wider">{label}</span>
        {icon && <span className="text-[var(--text-muted)]">{icon}</span>}
      </div>

      <div className="mt-3 flex items-baseline gap-2">
        <div className={`text-2xl sm:text-3xl font-semibold tracking-tight font-mono ${toneStyles[tone] || 'text-[var(--text-primary)]'}`}>
          {prefix && <span className="text-lg sm:text-xl text-[var(--text-muted)] font-sans mr-0.5">{prefix}</span>}
          {value}
          {suffix && <span className="text-xs text-[var(--text-muted)] font-sans ml-1">{suffix}</span>}
        </div>

        {delta && (
          <span
            className={`inline-flex items-center text-xs font-mono font-medium ${
              delta.isPositive ? 'text-emerald-500' : 'text-rose-500'
            }`}
          >
            {delta.isPositive ? (
              <ArrowUpRight className="w-3.5 h-3.5" />
            ) : (
              <ArrowDownRight className="w-3.5 h-3.5" />
            )}
            {delta.value}
          </span>
        )}
      </div>

      {subtitle && <p className="mt-1 text-xs text-[var(--text-muted)]">{subtitle}</p>}
    </Card>
  );
};
