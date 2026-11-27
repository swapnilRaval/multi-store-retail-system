import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { HourlySalesPoint } from '../types';
import { Clock } from 'lucide-react';
import { Card, CardHeader, CardContent } from './ui/Card';
import { EmptyState, LoadingSkeleton } from './Common';

interface SalesChartProps {
  data?: HourlySalesPoint[];
  isLoading: boolean;
}

export const SalesChart: React.FC<SalesChartProps> = ({ data, isLoading }) => {
  if (isLoading && !data) {
    return (
      <Card className="p-5">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)] mb-4">Sales by Hour</h3>
        <LoadingSkeleton rows={4} height="h-10" />
      </Card>
    );
  }

  const chartData = (data ?? []).map((d) => ({
    hour: d.hour,
    sales: parseFloat(d.sales),
    formattedSales: d.sales,
    count: d.transaction_count,
  }));

  const hasData = chartData.some((d) => d.sales > 0);

  return (
    <Card className="flex flex-col justify-between h-full">
      <CardHeader
        title={
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-indigo-400" />
            <span>Hourly Sales Velocity</span>
          </div>
        }
        description="Completed transaction volume across store hours (06:00 - 22:00)"
      />

      <CardContent>
        {!hasData ? (
          <EmptyState
            title="No Sales Activity"
            description="No completed sales transactions recorded for this business date."
          />
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="var(--border-subtle)" />
                <XAxis
                  dataKey="hour"
                  tick={{ fontSize: 10, fill: 'var(--text-muted)', fontFamily: 'JetBrains Mono' }}
                  axisLine={{ stroke: 'var(--border-subtle)' }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fontSize: 10, fill: 'var(--text-muted)', fontFamily: 'JetBrains Mono' }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(val) => `$${val}`}
                />
                <Tooltip
                  cursor={{ fill: 'var(--border-subtle)' }}
                  formatter={(val: any, _name: any, item: any) => [
                    `$${item.payload.formattedSales} (${item.payload.count} transactions)`,
                    'Net Sales',
                  ]}
                  labelFormatter={(label) => `Time: ${label}:00`}
                  contentStyle={{
                    backgroundColor: 'var(--surface-elevated)',
                    borderRadius: '8px',
                    boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.2)',
                    border: '1px solid var(--border-strong)',
                    fontSize: '11px',
                    fontFamily: 'JetBrains Mono',
                    color: 'var(--text-primary)',
                  }}
                  itemStyle={{ color: 'var(--accent)' }}
                />
                <Bar dataKey="sales" fill="var(--accent)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  );
};
