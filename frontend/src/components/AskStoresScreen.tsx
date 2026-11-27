import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import {
  MessageSquare,
  Search,
  Sparkles,
  Database,
  Code2,
  Table,
  HelpCircle,
  AlertCircle,
  Send,
  Calendar,
  Store,
  Layers,
  ChevronDown,
  ChevronRight,
  ShieldAlert,
  Terminal,
  Copy,
  Check
} from 'lucide-react';
import { askStoresQuery } from '../api/client';
import { Card, CardHeader, CardContent } from './ui/Card';
import { Badge } from './ui/Badge';

interface AskStoresScreenProps {
  selectedStore: string;
}

const PRESET_QUERIES = [
  {
    title: 'Top Items by Revenue',
    query: 'What are the top selling items by revenue in BL01?',
    icon: Sparkles,
  },
  {
    title: 'Sales Comparison',
    query: 'Compare Week 1 vs Week 2 sales for BL01',
    icon: Calendar,
  },
  {
    title: 'Cashier Void Rates',
    query: 'Which cashier has the highest void rate in BL01?',
    icon: AlertCircle,
  },
  {
    title: 'Tender Breakdown',
    query: 'What is the payment tender breakdown for October?',
    icon: Layers,
  },
  {
    title: 'Hourly Customer Traffic',
    query: 'Show hourly customer traffic on October 10',
    icon: Store,
  },
  {
    title: 'EOD Reconciliations',
    query: 'Summarize EOD reconciliations and anomalies',
    icon: Table,
  },
  {
    title: 'Business Accounts',
    query: 'Show business accounts balance and usage',
    icon: Database,
  },
  {
    title: 'Unanswerable Question',
    query: 'What will the weather be in Lakeport tomorrow?',
    icon: HelpCircle,
  },
];

export const AskStoresScreen: React.FC<AskStoresScreenProps> = ({ selectedStore }) => {
  const [question, setQuestion] = useState('');
  const [showToolDetails, setShowToolDetails] = useState<boolean>(true);
  const [copiedCode, setCopiedCode] = useState(false);

  const queryMutation = useMutation({
    mutationFn: (q: string) => askStoresQuery(q, selectedStore),
  });

  const handleAsk = (q: string) => {
    if (!q.trim()) return;
    setQuestion(q);
    queryMutation.mutate(q);
  };

  const copyCode = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 2000);
  };

  const response = queryMutation.data;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <Card>
        <div className="p-5 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-[var(--accent)]/10 text-[var(--accent)] border border-[var(--accent)]/20">
                <MessageSquare className="w-4 h-4" />
              </span>
              <h2 className="text-lg font-semibold text-[var(--text-primary)] tracking-tight">
                Ask Your Stores (Module 5B)
              </h2>
              <Badge variant="accent" size="sm">
                Structured Tool Agent
              </Badge>
            </div>
            <p className="text-xs text-[var(--text-muted)] mt-1.5">
              Natural-language store intelligence powered strictly by a fixed suite of 8 audited Python functions. Raw SQL and arithmetic hallucination are mathematically barred.
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs font-medium text-[var(--text-muted)] bg-[var(--surface-elevated)] px-3 py-1.5 rounded-lg border border-[var(--border-subtle)]">
            <Store className="w-3.5 h-3.5 text-[var(--accent)]" />
            <span>Store Context: <strong className="font-mono text-[var(--text-primary)]">{selectedStore}</strong></span>
          </div>
        </div>
      </Card>

      {/* Query Input Card */}
      <Card>
        <div className="p-5 space-y-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk(question);
            }}
            className="flex items-center gap-2.5"
          >
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-[var(--text-muted)] absolute left-3.5 top-3" />
              <input
                type="text"
                placeholder="Ask about revenue trends, top items, void rates, tender distributions..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 text-xs rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:outline-none focus:border-[var(--accent)] transition"
              />
            </div>

            <button
              type="submit"
              disabled={queryMutation.isPending || !question.trim()}
              className="flex items-center gap-1.5 px-4 py-2.5 text-xs font-semibold text-white bg-[var(--accent)] hover:bg-[var(--accent)]/90 rounded-lg shadow-sm transition disabled:opacity-50 flex-shrink-0"
            >
              <Send className="w-3.5 h-3.5" />
              {queryMutation.isPending ? 'Executing...' : 'Ask Assistant'}
            </button>
          </form>

          {/* Preset Questions Chips */}
          <div className="space-y-1.5 pt-1">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Pre-built Operational Queries:
            </span>
            <div className="flex flex-wrap gap-1.5">
              {PRESET_QUERIES.map((preset) => {
                const Icon = preset.icon;
                return (
                  <button
                    key={preset.title}
                    onClick={() => handleAsk(preset.query)}
                    className="flex items-center gap-1.5 px-2.5 py-1 bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] border border-[var(--border-subtle)] hover:border-[var(--accent)]/30 rounded-md text-xs font-medium transition"
                  >
                    <Icon className="w-3 h-3 text-[var(--text-muted)]" />
                    <span>{preset.title}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </Card>

      {/* Query Execution Status */}
      {queryMutation.isPending && (
        <Card>
          <div className="p-12 text-center space-y-3">
            <div className="w-8 h-8 border-3 border-[var(--accent)] border-t-transparent rounded-full animate-spin mx-auto" />
            <div className="text-sm font-semibold text-[var(--text-primary)]">
              Selecting Parameterized Query Function...
            </div>
            <p className="text-xs text-[var(--text-muted)] max-w-md mx-auto">
              Model is selecting from the 8 validated tools, executing Decimal-safe aggregations in PostgreSQL, and synthesizing audited findings.
            </p>
          </div>
        </Card>
      )}

      {queryMutation.isError && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-400 text-xs font-medium flex items-center gap-2.5">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>Error answering query: {(queryMutation.error as any).message}</span>
        </div>
      )}

      {/* Answer & Data Display Card */}
      {response && (
        <div className="space-y-5">
          {/* Natural Language Answer Box */}
          <Card>
            <div className="p-5 space-y-4">
              <div className="flex items-start justify-between gap-4 border-b border-[var(--border-subtle)] pb-3">
                <div className="space-y-1">
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)] block">
                    User Question
                  </span>
                  <h3 className="text-sm font-semibold text-[var(--text-primary)]">
                    {response.question}
                  </h3>
                </div>

                {response.tool_called && (
                  <Badge variant="accent" size="sm" mono>
                    <Terminal className="w-3 h-3 mr-1" />
                    {response.tool_called}()
                  </Badge>
                )}
              </div>

              {/* Answer Text */}
              <div className={`p-4 rounded-xl border ${
                response.is_unanswerable
                  ? 'bg-amber-500/10 border-amber-500/20 text-amber-200'
                  : 'bg-[var(--surface-elevated)] border-[var(--border-subtle)] text-[var(--text-primary)]'
              }`}>
                <div className="flex items-start gap-3">
                  {response.is_unanswerable ? (
                    <HelpCircle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
                  ) : (
                    <Sparkles className="w-4 h-4 text-[var(--accent)] flex-shrink-0 mt-0.5" />
                  )}
                  <div className="text-xs font-normal leading-relaxed">
                    {response.answer}
                  </div>
                </div>
              </div>

              {/* Query Used & Tool Inspection Box */}
              {response.parameters && (
                <div className="border border-[var(--border-subtle)] rounded-lg overflow-hidden">
                  <div className="w-full px-3.5 py-2 bg-[var(--surface-elevated)] flex items-center justify-between text-xs font-medium text-[var(--text-secondary)]">
                    <span className="flex items-center gap-2">
                      <Code2 className="w-3.5 h-3.5 text-[var(--accent)]" />
                      Function Signature & Parameters Used
                    </span>
                    <button
                      onClick={() => copyCode(JSON.stringify({ tool: response.tool_called, params: response.parameters }, null, 2))}
                      className="inline-flex items-center gap-1 text-[11px] font-mono text-[var(--text-muted)] hover:text-[var(--text-primary)] transition"
                    >
                      {copiedCode ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                      {copiedCode ? 'Copied' : 'Copy'}
                    </button>
                  </div>

                  <div className="p-3 bg-[var(--surface-elevated)] font-mono text-xs text-[var(--text-muted)] overflow-x-auto border-t border-[var(--border-subtle)]">
                    <div className="text-[var(--accent)] font-semibold mb-1">
                      {response.tool_called}(
                    </div>
                    {Object.entries(response.parameters).map(([key, val]) => (
                      <div key={key} className="pl-4">
                        <span className="text-[var(--text-secondary)]">{key}</span>: <span className="text-emerald-400">"{String(val)}"</span>,
                      </div>
                    ))}
                    <div className="text-[var(--accent)] font-semibold">
                      )
                    </div>
                  </div>
                </div>
              )}
            </div>
          </Card>

          {/* Raw Tabular Result Table */}
          {response.result_table && response.result_table.length > 0 && (
            <Card>
              <div className="p-3.5 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
                <h4 className="font-semibold text-xs text-[var(--text-primary)] flex items-center gap-2">
                  <Table className="w-3.5 h-3.5 text-[var(--accent)]" />
                  Source Data Table ({response.result_table.length} rows)
                </h4>
                <span className="text-[11px] font-mono text-[var(--text-muted)]">
                  Audited PostgreSQL Query Result
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-[var(--text-secondary)]">
                  <thead className="bg-[var(--surface-elevated)] border-b border-[var(--border-subtle)] text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                    <tr>
                      {response.columns?.map((col) => (
                        <th key={col} className="py-2.5 px-3 whitespace-nowrap">
                          {col.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--border-subtle)] font-mono text-xs">
                    {response.result_table.map((row, idx) => (
                      <tr key={idx} className="hover:bg-[var(--surface-hover)] transition">
                        {response.columns?.map((col) => (
                          <td key={col} className="py-2.5 px-3 whitespace-nowrap text-[var(--text-primary)]">
                            {row[col] !== undefined ? String(row[col]) : '—'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
};
