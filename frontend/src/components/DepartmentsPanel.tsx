import React from 'react';
import { Layers } from 'lucide-react';
import { DepartmentBreakdownItem } from '../types';
import { Card, CardHeader, CardContent } from './ui/Card';
import { EmptyState, LoadingSkeleton } from './Common';

interface DepartmentsPanelProps {
  data?: DepartmentBreakdownItem[];
  isLoading: boolean;
}

export const DepartmentsPanel: React.FC<DepartmentsPanelProps> = ({ data, isLoading }) => {
  if (isLoading && !data) {
    return (
      <Card className="p-5">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)] mb-4">Department Performance</h3>
        <LoadingSkeleton rows={4} height="h-8" />
      </Card>
    );
  }

  const items = data ?? [];

  return (
    <Card className="h-full">
      <CardHeader
        title={
          <div className="flex items-center gap-2">
            <Layers className="w-4 h-4 text-[var(--accent)]" />
            <span>Department Share</span>
          </div>
        }
        description="Net item sales excluding cashier voids"
      />

      <CardContent>
        {items.length === 0 ? (
          <EmptyState title="No Sales by Department" description="No item sales recorded for this date." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-[var(--text-primary)]">
              <thead>
                <tr className="border-b border-[var(--border-subtle)] text-[11px] uppercase font-semibold text-[var(--text-muted)]">
                  <th className="pb-2">Dept</th>
                  <th className="pb-2">Name</th>
                  <th className="pb-2 text-right">Qty</th>
                  <th className="pb-2 text-right">Sales ($)</th>
                  <th className="pb-2 text-right">Share</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {items.map((dept) => (
                  <tr key={dept.department_code} className="hover:bg-[var(--surface-hover)] transition">
                    <td className="py-2.5 font-mono font-bold text-[var(--accent)]">{dept.department_code}</td>
                    <td className="py-2.5 text-[var(--text-primary)] font-medium">{dept.department_name}</td>
                    <td className="py-2.5 text-right font-mono text-[var(--text-secondary)]">{dept.quantity}</td>
                    <td className="py-2.5 text-right font-mono font-bold text-[var(--text-primary)]">${dept.sales}</td>
                    <td className="py-2.5 text-right font-mono text-[var(--accent)] font-semibold">{dept.percentage}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
