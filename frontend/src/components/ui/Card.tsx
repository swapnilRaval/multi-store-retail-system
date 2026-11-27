import React from 'react';

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode;
  className?: string;
  elevated?: boolean;
}

export const Card: React.FC<CardProps> = ({ children, className = '', elevated = false, ...props }) => {
  return (
    <div
      className={`rounded-lg border border-[var(--border-subtle)] ${
        elevated ? 'bg-[var(--surface-elevated)]' : 'bg-[var(--surface-base)]'
      } text-[var(--text-primary)] transition-all duration-150 ${className}`}
      {...props}
    >
      {children}
    </div>
  );
};

export const CardHeader: React.FC<{
  title: React.ReactNode;
  description?: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}> = ({ title, description, action, className = '' }) => {
  return (
    <div className={`p-4 sm:p-5 border-b border-[var(--border-subtle)] flex items-center justify-between gap-4 ${className}`}>
      <div>
        <h3 className="text-sm font-semibold tracking-tight text-[var(--text-primary)]">{title}</h3>
        {description && <p className="text-xs text-[var(--text-secondary)] mt-0.5">{description}</p>}
      </div>
      {action && <div className="flex-shrink-0">{action}</div>}
    </div>
  );
};

export const CardContent: React.FC<{ children: React.ReactNode; className?: string }> = ({
  children,
  className = '',
}) => {
  return <div className={`p-4 sm:p-5 ${className}`}>{children}</div>;
};
