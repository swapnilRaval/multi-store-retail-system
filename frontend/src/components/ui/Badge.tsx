import React from 'react';

export type BadgeVariant = 'success' | 'warning' | 'danger' | 'neutral' | 'accent';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  children: React.ReactNode;
  dot?: boolean;
  className?: string;
  mono?: boolean;
  size?: 'sm' | 'md';
}

const variantStyles: Record<BadgeVariant, { bg: string; text: string; border: string; dotColor: string }> = {
  success: {
    bg: 'bg-[var(--status-success-bg)]',
    text: 'text-[var(--status-success)]',
    border: 'border-[var(--status-success-border)]',
    dotColor: 'bg-[var(--status-success)]',
  },
  warning: {
    bg: 'bg-[var(--status-warning-bg)]',
    text: 'text-[var(--status-warning)]',
    border: 'border-[var(--status-warning-border)]',
    dotColor: 'bg-[var(--status-warning)]',
  },
  danger: {
    bg: 'bg-[var(--status-danger-bg)]',
    text: 'text-[var(--status-danger)]',
    border: 'border-[var(--status-danger-border)]',
    dotColor: 'bg-[var(--status-danger)]',
  },
  neutral: {
    bg: 'bg-[var(--status-neutral-bg)]',
    text: 'text-[var(--status-neutral)]',
    border: 'border-[var(--status-neutral-border)]',
    dotColor: 'bg-[var(--status-neutral)]',
  },
  accent: {
    bg: 'bg-[var(--accent-subtle)]',
    text: 'text-[var(--accent)]',
    border: 'border-[var(--accent)]/30',
    dotColor: 'bg-[var(--accent)]',
  },
};

export const Badge: React.FC<BadgeProps> = ({
  variant = 'neutral',
  children,
  dot = false,
  mono = false,
  size = 'md',
  className = '',
  ...props
}) => {
  const styles = variantStyles[variant];
  const sizeClasses = size === 'sm' ? 'px-1.5 py-0.5 text-[10px]' : 'px-2 py-0.5 text-xs';

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-medium rounded-full border ${styles.bg} ${styles.text} ${styles.border} ${sizeClasses} ${
        mono ? 'font-mono' : ''
      } ${className}`}
      {...props}
    >
      {dot && <span className={`w-1.5 h-1.5 rounded-full ${styles.dotColor}`} />}
      {children}
    </span>
  );
};
