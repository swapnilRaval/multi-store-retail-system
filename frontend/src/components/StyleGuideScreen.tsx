import React, { useState } from 'react';
import {
  Card,
  CardHeader,
  CardContent,
  Badge,
  StatCard,
  DataTable,
  Modal,
  LiveIndicator,
} from './ui';
import {
  Sparkles,
  DollarSign,
  ShoppingCart,
  Users,
  Search,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  ExternalLink,
} from 'lucide-react';

export const StyleGuideScreen: React.FC = () => {
  const [modalOpen, setModalOpen] = useState(false);
  const [sampleInput, setSampleInput] = useState('Whole Milk 1 Gallon');

  const sampleTableData = [
    {
      seq: '100042',
      time: '14:22:05',
      type: 'SALE',
      register: 'R1',
      staff: 'Staff #201',
      net: '142.50',
      tax: '11.40',
      total: '153.90',
      status: 'MATCHED' as const,
    },
    {
      seq: '100043',
      time: '14:24:18',
      type: 'VOID',
      register: 'R2',
      staff: 'Staff #204',
      net: '-24.99',
      tax: '-2.00',
      total: '-26.99',
      status: 'REVIEW' as const,
    },
    {
      seq: '100044',
      time: '14:28:40',
      type: 'SALE',
      register: 'R1',
      staff: 'Staff #201',
      net: '34.20',
      tax: '2.74',
      total: '36.94',
      status: 'MATCHED' as const,
    },
    {
      seq: '100045',
      time: '14:31:12',
      type: 'REFUND',
      register: 'R3 (Self)',
      staff: 'Auto',
      net: '-8.50',
      tax: '-0.68',
      total: '-9.18',
      status: 'MISMATCH' as const,
    },
  ];

  return (
    <div className="space-y-8 w-full pb-16">
      {/* Page Title & Intro */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-[var(--border-subtle)]">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-[var(--accent)] uppercase tracking-widest">
            <span>Phase 3.5</span>
            <span>•</span>
            <span>Design System & UI Primitives</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--text-primary)] mt-1">
            Component Architecture & Visual Style Guide
          </h1>
          <p className="text-sm text-[var(--text-secondary)] mt-1">
            CRM-grade visual language inspired by Linear, Stripe & Vercel. Dual dark/light theme support engineered for dense financial auditing and AI transparency.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <LiveIndicator lastUpdated="15:38:12 UTC" />
          <button
            onClick={() => setModalOpen(true)}
            className="px-3.5 py-1.5 rounded-md text-xs font-medium text-white bg-[var(--accent)] hover:opacity-90 transition shadow-sm"
          >
            Preview Modal Dialog
          </button>
        </div>
      </div>

      {/* 1. Color Palette Tokens */}
      <section className="space-y-3">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
          1. Tonal Hierarchy & Surface Separation (1px Hairline Borders, Adaptive Theme Tokens)
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="p-4 rounded-lg bg-[var(--bg-canvas)] border border-[var(--border-subtle)]">
            <div className="h-6 w-full rounded bg-[var(--bg-canvas)] border border-[var(--border-strong)] mb-2" />
            <div className="text-xs font-semibold text-[var(--text-primary)]">Canvas</div>
            <div className="text-[10px] font-mono text-[var(--text-muted)]">--bg-canvas</div>
          </div>
          <div className="p-4 rounded-lg bg-[var(--surface-base)] border border-[var(--border-subtle)]">
            <div className="h-6 w-full rounded bg-[var(--surface-base)] border border-[var(--border-strong)] mb-2" />
            <div className="text-xs font-semibold text-[var(--text-primary)]">Surface Base</div>
            <div className="text-[10px] font-mono text-[var(--text-muted)]">--surface-base</div>
          </div>
          <div className="p-4 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
            <div className="h-6 w-full rounded bg-[var(--surface-elevated)] border border-[var(--border-strong)] mb-2" />
            <div className="text-xs font-semibold text-[var(--text-primary)]">Surface Elevated</div>
            <div className="text-[10px] font-mono text-[var(--text-muted)]">--surface-elevated</div>
          </div>
          <div className="p-4 rounded-lg bg-[var(--surface-hover)] border border-[var(--border-subtle)]">
            <div className="h-6 w-full rounded bg-[var(--surface-hover)] border border-[var(--border-strong)] mb-2" />
            <div className="text-xs font-semibold text-[var(--text-primary)]">Surface Hover</div>
            <div className="text-[10px] font-mono text-[var(--text-muted)]">--surface-hover</div>
          </div>
          <div className="p-4 rounded-lg bg-[var(--surface-base)] border border-[var(--accent)]/30">
            <div className="h-6 w-full rounded bg-[var(--accent)] mb-2" />
            <div className="text-xs font-semibold text-[var(--accent)]">Brand Accent</div>
            <div className="text-[10px] font-mono text-[var(--text-muted)]">--accent</div>
          </div>
          <div className="p-4 rounded-lg bg-[var(--surface-base)] border border-[var(--border-subtle)]">
            <div className="h-6 w-full rounded bg-[var(--border-subtle)] mb-2" />
            <div className="text-xs font-semibold text-[var(--text-primary)]">Hairline Border</div>
            <div className="text-[10px] font-mono text-[var(--text-muted)]">--border-subtle</div>
          </div>
        </div>
      </section>

      {/* 2. Semantic Status & AI Signature */}
      <section className="space-y-3">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
          2. Semantic Status System & AI Provenance Tokens (Desaturated, Muted)
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Card className="p-5">
            <h3 className="text-xs font-semibold text-[var(--text-primary)] mb-3">Semantic Financial Badges</h3>
            <div className="flex flex-wrap items-center gap-2.5">
              <Badge variant="success" dot>Matched ($0.00 Diff)</Badge>
              <Badge variant="warning" dot>Review Required (Pending)</Badge>
              <Badge variant="danger" dot>Discrepancy (EOD Mismatch)</Badge>
              <Badge variant="neutral">Routine Void (R1)</Badge>
              <Badge variant="neutral">Cash Drop</Badge>
              <Badge variant="accent" dot>AI Validated (Code-Checked)</Badge>
            </div>
            <p className="text-[11px] text-[var(--text-muted)] mt-3">
              Notice: Routine cashier voids and cash drops use neutral slate badges. Alarming red is strictly reserved for actual financial reconciliation mismatches.
            </p>
          </Card>

          <Card className="p-5 border-[var(--accent)]/30 bg-gradient-to-br from-[var(--accent-subtle)] via-[var(--surface-base)] to-[var(--surface-base)]">
            <div className="flex items-center gap-2 text-[var(--accent)] text-xs font-semibold mb-2">
              <Sparkles className="w-4 h-4" />
              <span>AI Feature Visual Signature</span>
            </div>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              Every AI-driven interaction (Module 5A Invoice Extraction and 5B Natural Query) carries a consistent electric indigo accent signature. AI output is visually accompanied by code validation indicators and parameter inspection cards so it is never a "black box."
            </p>
            <div className="mt-3 flex items-center gap-2">
              <Badge variant="accent" mono>FUNCTION: sales_by_department</Badge>
              <span className="text-[11px] font-mono text-emerald-600 dark:text-emerald-400 font-semibold">✓ Zero LLM Math</span>
            </div>
          </Card>
        </div>
      </section>

      {/* 3. Typography Scale & Tabular Numbers */}
      <section className="space-y-3">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
          3. Typography Scale & Tabular Monospace Financial Figures
        </h2>
        <Card className="p-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-3">
              <div className="text-[10px] uppercase font-mono text-[var(--text-muted)]">UI Text Scale (Inter)</div>
              <div>
                <span className="text-xs text-[var(--text-secondary)] block">text-xs (12px / 16px):</span>
                <span className="text-xs text-[var(--text-primary)]">Transaction sequence and register metadata labels</span>
              </div>
              <div>
                <span className="text-xs text-[var(--text-secondary)] block">text-sm (14px / 20px):</span>
                <span className="text-sm text-[var(--text-primary)]">Standard table cells, buttons, filter options, input values</span>
              </div>
              <div>
                <span className="text-xs text-[var(--text-secondary)] block">text-base (16px / 24px):</span>
                <span className="text-base font-semibold text-[var(--text-primary)]">Section headers, card summaries, breadcrumbs</span>
              </div>
              <div>
                <span className="text-xs text-[var(--text-secondary)] block">text-xl (20px / 28px):</span>
                <span className="text-xl font-bold text-[var(--text-primary)]">Module and Screen Titles</span>
              </div>
            </div>

            <div className="space-y-3 border-t md:border-t-0 md:border-l border-[var(--border-subtle)] md:pl-6">
              <div className="text-[10px] uppercase font-mono text-[var(--text-muted)]">Tabular Alignment (JetBrains Mono)</div>
              <div className="p-3 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)] font-mono text-xs space-y-1.5">
                <div className="flex justify-between">
                  <span className="text-[var(--text-secondary)]">Counter Gross Sales:</span>
                  <span className="text-[var(--text-primary)] font-semibold">$ 12,482.90</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[var(--text-secondary)]">Self-Checkout Gross:</span>
                  <span className="text-[var(--text-primary)] font-semibold">$  3,109.15</span>
                </div>
                <div className="flex justify-between border-t border-[var(--border-subtle)] pt-1.5">
                  <span className="text-[var(--text-secondary)]">Total Net Store Sales:</span>
                  <span className="text-emerald-600 dark:text-emerald-400 font-bold">$ 15,592.05</span>
                </div>
              </div>
              <p className="text-[11px] text-[var(--text-muted)]">
                With <code>font-variant-numeric: tabular-nums</code>, numbers align strictly down the decimal point.
              </p>
            </div>
          </div>
        </Card>
      </section>

      {/* 4. StatCards (Headline Figures) */}
      <section className="space-y-3">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
          4. StatCards (Operations Headline Metrics)
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            label="Total Gross Sales"
            value="15,592.05"
            prefix="$"
            delta={{ value: '+4.2%', isPositive: true, period: 'yesterday' }}
            icon={<DollarSign className="w-4 h-4" />}
          />
          <StatCard
            label="Transactions"
            value="684"
            delta={{ value: '+12', isPositive: true, period: 'yesterday' }}
            subtitle="Avg Basket $22.79"
            icon={<ShoppingCart className="w-4 h-4" />}
          />
          <StatCard
            label="Self-Checkout Ratio"
            value="24.8"
            suffix="%"
            delta={{ value: '-1.5%', isPositive: false, period: 'target 30%' }}
            subtitle="Counter: 75.2%"
            icon={<Users className="w-4 h-4" />}
          />
          <StatCard
            label="Gift Card Loads"
            value="450.00"
            prefix="$"
            subtitle="Excluded from Net Sales"
            icon={<CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />}
          />
        </div>
      </section>

      {/* 5. DataTable (Dense Financial Presentation) */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
            5. DataTable (High-Density Audit Table with Mono Numbers)
          </h2>
          <span className="text-[11px] font-mono text-[var(--text-muted)]">Showing 4 sample transactions</span>
        </div>
        <DataTable
          data={sampleTableData}
          keyExtractor={(r) => r.seq}
          columns={[
            {
              header: 'Seq #',
              accessorKey: 'seq',
              mono: true,
              cell: (r) => <span className="font-semibold text-[var(--text-primary)]">{r.seq}</span>,
            },
            {
              header: 'Timestamp',
              accessorKey: 'time',
              mono: true,
              cell: (r) => <span className="text-[var(--text-secondary)]">{r.time}</span>,
            },
            {
              header: 'Event',
              accessorKey: 'type',
              cell: (r) => (
                <span
                  className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                    r.type === 'SALE'
                      ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                      : r.type === 'VOID'
                      ? 'bg-slate-500/10 text-slate-600 dark:text-slate-400'
                      : 'bg-rose-500/10 text-rose-600 dark:text-rose-400'
                  }`}
                >
                  {r.type}
                </span>
              ),
            },
            {
              header: 'Register',
              accessorKey: 'register',
            },
            {
              header: 'Staff',
              accessorKey: 'staff',
              className: 'text-[var(--text-secondary)]',
            },
            {
              header: 'Net ($)',
              accessorKey: 'net',
              align: 'right',
              mono: true,
              cell: (r) => <span className="text-[var(--text-primary)] font-medium">${r.net}</span>,
            },
            {
              header: 'Tax ($)',
              accessorKey: 'tax',
              align: 'right',
              mono: true,
              cell: (r) => <span className="text-[var(--text-secondary)]">${r.tax}</span>,
            },
            {
              header: 'Grand Total',
              accessorKey: 'total',
              align: 'right',
              mono: true,
              cell: (r) => <span className="font-bold text-[var(--text-primary)]">${r.total}</span>,
            },
            {
              header: 'Reconciliation',
              align: 'center',
              cell: (r) => (
                <Badge
                  variant={
                    r.status === 'MATCHED'
                      ? 'success'
                      : r.status === 'REVIEW'
                      ? 'warning'
                      : 'danger'
                  }
                  dot
                >
                  {r.status}
                </Badge>
              ),
            },
          ]}
        />
      </section>

      {/* 6. Form Controls & Interactive Inputs */}
      <section className="space-y-3">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[var(--text-secondary)]">
          6. Form Controls, Inputs & Button Hierarchy
        </h2>
        <Card className="p-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                Item Description (Standard Input)
              </label>
              <input
                type="text"
                value={sampleInput}
                onChange={(e) => setSampleInput(e.target.value)}
                className="w-full px-3 py-1.5 text-xs rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:outline-none focus:border-[var(--accent)] focus:ring-1 focus:ring-[var(--accent)] transition"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                Target Retail Margin (Mono Numeric)
              </label>
              <div className="relative">
                <input
                  type="number"
                  defaultValue="35.0"
                  className="w-full px-3 py-1.5 text-xs font-mono rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-emerald-600 dark:text-emerald-400 font-bold focus:outline-none focus:border-[var(--accent)] transition"
                />
                <span className="absolute right-3 top-1.5 text-xs font-mono text-[var(--text-muted)]">%</span>
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                Actions & Button States
              </label>
              <div className="flex items-center gap-2">
                <button className="px-3 py-1.5 rounded-md text-xs font-medium text-white bg-[var(--accent)] hover:opacity-90 transition shadow-sm">
                  Primary Action
                </button>
                <button className="px-3 py-1.5 rounded-md text-xs font-medium text-[var(--text-primary)] bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] border border-[var(--border-subtle)] transition">
                  Secondary
                </button>
                <button className="px-3 py-1.5 rounded-md text-xs font-medium text-rose-600 dark:text-rose-400 bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/20 transition">
                  Reject
                </button>
              </div>
            </div>
          </div>
        </Card>
      </section>

      {/* Sample Modal */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Edit Item Price & Synchronize with Hub"
        description="Emits an in-store change file to data_package/inbox with status PENDING"
        footer={
          <>
            <button
              onClick={() => setModalOpen(false)}
              className="px-3 py-1.5 rounded-md text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition"
            >
              Cancel
            </button>
            <button
              onClick={() => setModalOpen(false)}
              className="px-3.5 py-1.5 rounded-md text-xs font-medium text-white bg-[var(--accent)] hover:opacity-90 transition"
            >
              Confirm & Queue Change
            </button>
          </>
        }
      >
        <div className="space-y-4">
          <div className="p-3 rounded-lg bg-[var(--accent-subtle)] border border-[var(--accent)]/20 text-xs text-[var(--accent)] flex items-start gap-2.5">
            <Sparkles className="w-4 h-4 text-[var(--accent)] flex-shrink-0 mt-0.5" />
            <div>
              <strong>In-Store Change Protocol:</strong> The change is recorded in PostgreSQL and atomically renamed in <code>inbox/</code>. Once the hub emits an ACK into <code>outbox/</code>, the price is officially updated.
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <span className="text-[10px] uppercase font-mono text-[var(--text-muted)] block mb-1">Item Code</span>
              <div className="p-2 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)] font-mono text-xs text-[var(--text-primary)]">
                200000090029 (000)
              </div>
            </div>
            <div>
              <span className="text-[10px] uppercase font-mono text-[var(--text-muted)] block mb-1">Department</span>
              <div className="p-2 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-xs text-[var(--text-primary)]">
                51 - Bottle Deposit
              </div>
            </div>
          </div>

          <div>
            <span className="text-[10px] uppercase font-mono text-[var(--text-muted)] block mb-1">New Retail Price ($)</span>
            <input
              type="text"
              defaultValue="0.25"
              className="w-full px-3 py-2 text-sm font-mono font-bold text-emerald-600 dark:text-emerald-400 rounded bg-[var(--surface-elevated)] border border-[var(--border-subtle)] focus:outline-none focus:border-[var(--accent)]"
            />
          </div>
        </div>
      </Modal>
    </div>
  );
};
