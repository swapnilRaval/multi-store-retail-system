import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  FileText,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  Sparkles,
  TrendingUp,
  Send,
  Save,
  RefreshCw,
  Percent,
  Sliders,
  DollarSign,
  ShieldCheck,
  Check,
  FileSpreadsheet,
  Image,
  Layers,
  ChevronRight
} from 'lucide-react';
import {
  fetchSampleInvoices,
  extractInvoice,
  fetchPricingSuggestions,
  confirmInvoice,
  submitPriceChange
} from '../api/client';
import {
  SampleInvoiceFile,
  ValidatedInvoice,
  ValidatedInvoiceLine,
  PricingSuggestion,
  PriceChangeItemInput
} from '../types';
import { Card, CardHeader, CardContent } from './ui/Card';
import { Badge } from './ui/Badge';

interface InvoiceCaptureScreenProps {
  selectedStore: string;
  onNavigateToPipeline?: () => void;
}

export const InvoiceCaptureScreen: React.FC<InvoiceCaptureScreenProps> = ({
  selectedStore,
  onNavigateToPipeline
}) => {
  const queryClient = useQueryClient();
  const [selectedFile, setSelectedFile] = useState<string>('');
  const [targetMargin, setTargetMargin] = useState<number>(35.0);
  const [pipelineSuccess, setPipelineSuccess] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);

  // 1. Fetch sample invoices
  const { data: sampleFiles, isLoading: isLoadingSamples } = useQuery({
    queryKey: ['sample-invoices'],
    queryFn: fetchSampleInvoices,
  });

  // 2. Extract & Validate Mutation
  const extractMutation = useMutation({
    mutationFn: (filePath: string) => extractInvoice(filePath, selectedStore),
    onSuccess: (data) => {
      pricingMutation.mutate({ invoice: data, margin: targetMargin });
    }
  });

  // 3. Margin Suggestion Mutation
  const pricingMutation = useMutation({
    mutationFn: ({ invoice, margin }: { invoice: ValidatedInvoice; margin: number }) =>
      fetchPricingSuggestions(invoice, margin)
  });

  // 4. Send to Phase 5 Price Change Pipeline Mutation
  const sendToPipelineMutation = useMutation({
    mutationFn: (items: PriceChangeItemInput[]) =>
      submitPriceChange({
        store_id: selectedStore,
        items
      }),
    onSuccess: (data) => {
      setPipelineSuccess(`Price change ${data.change_id} emitted to hub inbox via Module 4 pipeline!`);
      queryClient.invalidateQueries({ queryKey: ['price-list'] });
      queryClient.invalidateQueries({ queryKey: ['price-changes'] });
      setTimeout(() => setPipelineSuccess(null), 8000);
    }
  });

  // 5. Confirm & Save Purchase Mutation
  const confirmPurchaseMutation = useMutation({
    mutationFn: (payload: any) => confirmInvoice(payload),
    onSuccess: (data) => {
      setSaveSuccess(`Purchase invoice ${data.invoice_number} successfully recorded in database!`);
      setTimeout(() => setSaveSuccess(null), 8000);
    }
  });

  const handleSelectSample = (filePath: string) => {
    setSelectedFile(filePath);
    setPipelineSuccess(null);
    setSaveSuccess(null);
    extractMutation.mutate(filePath);
  };

  const handleMarginChange = (val: number) => {
    setTargetMargin(val);
    if (extractMutation.data) {
      pricingMutation.mutate({ invoice: extractMutation.data, margin: val });
    }
  };

  const handleSendToPipeline = () => {
    if (!pricingMutation.data || pricingMutation.data.length === 0) return;
    const items: PriceChangeItemInput[] = pricingMutation.data.map((s) => ({
      action: 'update',
      code: s.item_code,
      variant: s.variant_code || '000',
      description: s.description,
      price: parseFloat(s.suggested_price),
      dept: s.department_code,
    }));
    sendToPipelineMutation.mutate(items);
  };

  const handleConfirmPurchase = () => {
    const inv = extractMutation.data;
    if (!inv) return;
    const payload = {
      supplier_name: inv.supplier_name,
      invoice_number: inv.invoice_number,
      invoice_date: inv.invoice_date,
      due_date: inv.due_date,
      terms: inv.terms,
      po_number: inv.po_number,
      store_id: inv.store_id || selectedStore,
      file_path: selectedFile,
      subtotal: inv.computed_subtotal,
      fees: inv.fees,
      discounts: inv.discounts,
      total_amount: inv.computed_total,
      validation_flags: inv.validation_flags,
      lines: inv.lines.map((l) => ({
        raw_item_code: l.raw_item_code,
        description: l.description,
        quantity_cases: l.quantity_cases,
        units_per_case: l.units_per_case,
        case_cost: l.case_cost,
        unit_cost: l.computed_unit_cost,
        line_total: l.computed_line_total,
        matched_item_code: l.matched_item_code,
        matched_variant_code: l.matched_variant_code,
        match_confidence: l.match_confidence,
        match_type: l.match_type,
        validation_notes: l.validation_flags.join('; '),
      }))
    };
    confirmPurchaseMutation.mutate(payload);
  };

  const invoice = extractMutation.data;
  const selectedFileInfo = sampleFiles?.find((f) => f.file_path === selectedFile);

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <Card>
        <div className="p-5 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-[var(--accent)]/10 text-[var(--accent)] border border-[var(--accent)]/20">
                <Sparkles className="w-4 h-4" />
              </span>
              <h2 className="text-lg font-semibold text-[var(--text-primary)] tracking-tight">
                AI Supplier Invoice Capture (Module 5A)
              </h2>
              <Badge variant="accent" size="sm">
                Vision AI + Decimal Engine
              </Badge>
            </div>
            <p className="text-xs text-[var(--text-muted)] mt-1.5">
              Extract supplier invoices, perform Python Decimal arithmetic verification, fuzzy match against store catalog, and compute retail pricing suggestions.
            </p>
          </div>

          {onNavigateToPipeline && (
            <button
              onClick={onNavigateToPipeline}
              className="px-3 py-1.5 text-xs font-semibold text-[var(--text-secondary)] hover:text-[var(--text-primary)] bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] border border-[var(--border-subtle)] rounded-lg transition"
            >
              Change Pipeline
            </button>
          )}
        </div>
      </Card>

      {/* Success Notification */}
      {pipelineSuccess && (
        <div className="p-3.5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl flex items-center justify-between text-emerald-400 text-xs font-medium">
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
            <span>{pipelineSuccess}</span>
          </div>
          {onNavigateToPipeline && (
            <button
              onClick={onNavigateToPipeline}
              className="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold transition"
            >
              Open Pipeline
            </button>
          )}
        </div>
      )}

      {saveSuccess && (
        <div className="p-3.5 bg-indigo-500/10 border border-indigo-500/20 rounded-xl flex items-center gap-2.5 text-indigo-400 text-xs font-medium">
          <CheckCircle2 className="w-4 h-4 text-indigo-400 flex-shrink-0" />
          <span>{saveSuccess}</span>
        </div>
      )}

      {/* Invoice Selector Strip */}
      <Card>
        <div className="p-4 space-y-3">
          <div className="flex items-center justify-between">
            <label className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
              Select Sample Supplier Invoice (6 Diverse Formats)
            </label>
            <span className="text-[11px] font-mono text-[var(--text-muted)]">
              Store: {selectedStore}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {sampleFiles?.map((file: SampleInvoiceFile) => {
              const isSelected = selectedFile === file.file_path;
              const isPhoto = !file.is_pdf;
              const hasHandwritten = file.file_name.includes('GreenlineSupply');
              const hasNoCodes = file.file_name.includes('HarborCoffee') || file.file_name.includes('SunriseBakery') || file.file_name.includes('ValleyFreshDairy');

              return (
                <button
                  key={file.file_name}
                  onClick={() => handleSelectSample(file.file_path)}
                  className={`p-3 rounded-lg text-left border transition flex flex-col justify-between gap-2 ${
                    isSelected
                      ? 'border-[var(--accent)] bg-[var(--accent)]/10 ring-1 ring-[var(--accent)]'
                      : 'border-[var(--border-subtle)] bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)]'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="font-medium text-xs text-[var(--text-primary)] truncate">
                      {file.file_name}
                    </div>
                    <Badge variant={isPhoto ? 'warning' : 'neutral'} size="sm">
                      {isPhoto ? 'Photo' : 'PDF'}
                    </Badge>
                  </div>

                  <div className="flex flex-wrap gap-1.5 mt-0.5">
                    {hasHandwritten && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20">
                        Handwritten Note
                      </span>
                    )}
                    {hasNoCodes ? (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20">
                        No Barcodes
                      </span>
                    ) : (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        Printed UPCs
                      </span>
                    )}
                    <span className="px-1.5 py-0.5 rounded font-mono text-[10px] text-[var(--text-muted)] bg-[var(--surface-base)]">
                      {(file.file_size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </Card>

      {/* Extraction & Validation View */}
      {extractMutation.isPending && (
        <Card>
          <div className="p-12 text-center space-y-3">
            <RefreshCw className="w-8 h-8 text-[var(--accent)] animate-spin mx-auto" />
            <div className="text-sm font-semibold text-[var(--text-primary)]">
              Processing Invoice with Vision AI & Python Decimal Engine...
            </div>
            <p className="text-xs text-[var(--text-muted)] max-w-md mx-auto">
              Extracting line items, enforcing non-negotiable Python code-side arithmetic recalculation, and fuzzy-matching against store catalog.
            </p>
          </div>
        </Card>
      )}

      {extractMutation.isError && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-400 text-xs font-medium flex items-center gap-2.5">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>Error processing invoice: {(extractMutation.error as any).message}</span>
        </div>
      )}

      {invoice && (
        <div className="space-y-6">
          {/* Code-Side Math Audit Flags */}
          {invoice.validation_flags && invoice.validation_flags.length > 0 && (
            <div className="p-4 bg-amber-500/10 border border-amber-500/20 rounded-xl space-y-2">
              <div className="flex items-center gap-2 text-amber-300 font-semibold text-xs">
                <AlertTriangle className="w-4 h-4 text-amber-400 flex-shrink-0" />
                <span>Code-Side Arithmetic Audit Flags Detected ({invoice.validation_flags.length})</span>
              </div>
              <ul className="list-disc list-inside space-y-1 text-xs text-amber-300/90 pl-1 font-mono">
                {invoice.validation_flags.map((flag, idx) => (
                  <li key={idx} className="leading-relaxed">{flag}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Split Pane: Document Context & Structured Extraction */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Left Column: Document File Card */}
            <div className="lg:col-span-4 space-y-4">
              <Card>
                <div className="p-4 space-y-3">
                  <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
                    <h3 className="text-xs font-semibold text-[var(--text-primary)] flex items-center gap-1.5">
                      <FileText className="w-4 h-4 text-[var(--accent)]" />
                      Original Document
                    </h3>
                    <Badge variant={selectedFileInfo?.is_pdf ? 'neutral' : 'warning'} size="sm">
                      {selectedFileInfo?.is_pdf ? 'PDF Document' : 'Photo Image'}
                    </Badge>
                  </div>

                  <div className="p-4 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-center space-y-2">
                    <div className="w-12 h-12 rounded-xl bg-[var(--accent)]/10 text-[var(--accent)] flex items-center justify-center mx-auto">
                      {selectedFileInfo?.is_pdf ? <FileSpreadsheet className="w-6 h-6" /> : <Image className="w-6 h-6" />}
                    </div>
                    <div className="font-medium text-xs text-[var(--text-primary)] truncate">
                      {selectedFileInfo?.file_name}
                    </div>
                    <div className="font-mono text-[11px] text-[var(--text-muted)]">
                      {selectedFileInfo ? (selectedFileInfo.file_size / 1024).toFixed(1) : 0} KB • Direct Hub Feed
                    </div>
                  </div>

                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                      <span className="text-[var(--text-muted)]">Supplier Stated:</span>
                      <span className="font-medium text-[var(--text-primary)]">{invoice.supplier_name}</span>
                    </div>
                    <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                      <span className="text-[var(--text-muted)]">Invoice #:</span>
                      <span className="font-mono font-medium text-[var(--text-primary)]">{invoice.invoice_number}</span>
                    </div>
                    <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                      <span className="text-[var(--text-muted)]">Invoice Date:</span>
                      <span className="font-mono text-[var(--text-primary)]">{invoice.invoice_date}</span>
                    </div>
                    <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                      <span className="text-[var(--text-muted)]">Due / Terms:</span>
                      <span className="text-[var(--text-primary)]">{invoice.due_date || 'N/A'} ({invoice.terms || 'Net 30'})</span>
                    </div>
                    <div className="flex justify-between py-1 border-b border-[var(--border-subtle)]">
                      <span className="text-[var(--text-muted)]">PO Number:</span>
                      <span className="font-mono text-[var(--text-primary)]">{invoice.po_number || 'N/A'}</span>
                    </div>
                  </div>

                  <div className="pt-2 border-t border-[var(--border-subtle)]">
                    <div className="p-2.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] flex items-center justify-between">
                      <span className="text-xs text-[var(--text-muted)] font-medium">Audit Verification:</span>
                      <div className="flex items-center gap-1 text-emerald-400 text-xs font-medium">
                        <ShieldCheck className="w-4 h-4 text-emerald-400" />
                        Code Checked
                      </div>
                    </div>
                  </div>
                </div>
              </Card>

              {/* Purchase Record Confirmation Action */}
              <button
                onClick={handleConfirmPurchase}
                disabled={confirmPurchaseMutation.isPending}
                className="w-full flex items-center justify-center gap-2 px-4 py-2 text-xs font-semibold text-[var(--text-primary)] bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] border border-[var(--border-subtle)] rounded-lg transition disabled:opacity-50"
              >
                <Save className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                {confirmPurchaseMutation.isPending ? 'Saving...' : 'Confirm & Save Purchase Record'}
              </button>
            </div>

            {/* Right Column: Code-Verified Summary & Financials */}
            <div className="lg:col-span-8 space-y-4">
              {/* Financial Totals Card */}
              <Card>
                <div className="p-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
                  <div className="p-2.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
                    <span className="text-[10px] font-semibold uppercase text-[var(--text-muted)] block mb-1">Subtotal</span>
                    <span className="font-mono font-semibold text-xs text-[var(--text-primary)]">${invoice.computed_subtotal}</span>
                  </div>
                  <div className="p-2.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
                    <span className="text-[10px] font-semibold uppercase text-[var(--text-muted)] block mb-1">Fees / Freight</span>
                    <span className="font-mono font-semibold text-xs text-[var(--text-primary)]">${invoice.fees}</span>
                  </div>
                  <div className="p-2.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
                    <span className="text-[10px] font-semibold uppercase text-[var(--text-muted)] block mb-1">Discounts</span>
                    <span className="font-mono font-semibold text-xs text-rose-400">-${invoice.discounts}</span>
                  </div>
                  <div className="p-2.5 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)]">
                    <span className="text-[10px] font-semibold uppercase text-[var(--text-muted)] block mb-1">Computed Total</span>
                    <div className="flex items-center justify-center gap-1.5">
                      <span className="font-mono font-bold text-xs text-emerald-400">${invoice.computed_total}</span>
                      {invoice.total_mismatch && (
                        <Badge variant="danger" size="sm">
                          Mismatch
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              </Card>

              {/* Verified Line Items Table */}
              <Card>
                <div className="p-3.5 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
                  <h3 className="font-semibold text-xs text-[var(--text-primary)] flex items-center gap-2">
                    <Layers className="w-3.5 h-3.5 text-[var(--accent)]" />
                    Verified Line Items ({invoice.lines.length} items)
                  </h3>
                  <span className="text-[10px] font-mono text-[var(--text-muted)]">
                    Arithmetic strictly computed in Python Decimal
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-[var(--text-secondary)]">
                    <thead className="bg-[var(--surface-elevated)] border-b border-[var(--border-subtle)] text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                      <tr>
                        <th className="py-2.5 px-3">#</th>
                        <th className="py-2.5 px-3">Description / Code</th>
                        <th className="py-2.5 px-3 text-right">Cs / Units</th>
                        <th className="py-2.5 px-3 text-right">Case Cost</th>
                        <th className="py-2.5 px-3 text-right">Unit Cost</th>
                        <th className="py-2.5 px-3 text-right">Line Total</th>
                        <th className="py-2.5 px-3">Catalog Match</th>
                        <th className="py-2.5 px-3 text-right">Retail / Margin</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[var(--border-subtle)]">
                      {invoice.lines.map((l: ValidatedInvoiceLine) => {
                        const isExact = l.match_type === 'EXACT_CODE';
                        const isFuzzy = l.match_type === 'FUZZY_DESC';

                        return (
                          <tr key={l.line_number} className={`hover:bg-[var(--surface-hover)] transition ${
                            l.line_total_mismatch ? 'bg-rose-500/5' : ''
                          }`}>
                            <td className="py-2.5 px-3 font-mono text-[var(--text-muted)] text-[11px]">{l.line_number}</td>
                            <td className="py-2.5 px-3">
                              <div className="font-medium text-[var(--text-primary)] text-xs">{l.description}</div>
                              <div className="font-mono text-[10px] text-[var(--text-muted)] mt-0.5">
                                {l.raw_item_code || 'No code in doc'}
                              </div>
                              {l.line_total_mismatch && (
                                <div className="text-[10px] text-rose-400 font-mono mt-0.5 flex items-center gap-1">
                                  <AlertTriangle className="w-3 h-3 flex-shrink-0" />
                                  Stated ${l.extracted_line_total} ≠ Computed ${l.computed_line_total}
                                </div>
                              )}
                            </td>
                            <td className="py-2.5 px-3 text-right font-mono text-xs">
                              <span className="text-[var(--text-primary)] font-medium">{l.quantity_cases}</span>
                              <span className="text-[var(--text-muted)] text-[10px] ml-1">×{l.units_per_case}</span>
                            </td>
                            <td className="py-2.5 px-3 text-right font-mono text-xs text-[var(--text-primary)]">
                              ${l.case_cost}
                            </td>
                            <td className="py-2.5 px-3 text-right font-mono text-xs font-semibold text-[var(--text-primary)]">
                              ${parseFloat(l.computed_unit_cost).toFixed(2)}
                            </td>
                            <td className="py-2.5 px-3 text-right font-mono text-xs font-bold text-emerald-400">
                              ${l.computed_line_total}
                            </td>
                            <td className="py-2.5 px-3">
                              {l.matched_item_code ? (
                                <div className="space-y-0.5">
                                  <div className="font-medium text-xs text-[var(--text-primary)] truncate max-w-[150px]">
                                    {l.matched_description}
                                  </div>
                                  <div className="flex items-center gap-1.5">
                                    <span className="font-mono text-[10px] text-[var(--text-muted)]">{l.matched_item_code}</span>
                                    <Badge variant={isExact ? 'success' : 'neutral'} size="sm" mono>
                                      {isExact ? 'Exact UPC' : `${(parseFloat(l.match_confidence) * 100).toFixed(0)}% Match`}
                                    </Badge>
                                  </div>
                                </div>
                              ) : (
                                <Badge variant="warning" size="sm">
                                  New Item
                                </Badge>
                              )}
                            </td>
                            <td className="py-2.5 px-3 text-right">
                              {l.current_retail_price ? (
                                <div className="space-y-0.5">
                                  <span className="font-mono font-medium text-xs text-[var(--text-primary)]">${l.current_retail_price}</span>
                                  <div className="text-[10px] font-mono text-emerald-400">
                                    {l.current_margin_pct}% margin
                                  </div>
                                </div>
                              ) : (
                                <span className="text-[var(--text-muted)] font-mono text-xs">—</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </Card>
            </div>
          </div>

          {/* Pricing Suggestion & Module 4 Pipeline Handoff */}
          {pricingMutation.data && pricingMutation.data.length > 0 && (
            <Card>
              <div className="p-4 space-y-4">
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 border-b border-[var(--border-subtle)] pb-3">
                  <div>
                    <h3 className="text-xs font-semibold text-[var(--text-primary)] flex items-center gap-2">
                      <TrendingUp className="w-4 h-4 text-[var(--accent)]" />
                      Margin Adjuster & Retail Price Suggestions
                    </h3>
                    <p className="text-[11px] text-[var(--text-muted)] mt-0.5">
                      Python Decimal formula: <span className="font-mono">Price = UnitCost / (1 - Margin)</span> with .99 retail ending rule
                    </p>
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2 bg-[var(--surface-elevated)] px-2.5 py-1 rounded-lg border border-[var(--border-subtle)]">
                      <Sliders className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                      <span className="text-xs text-[var(--text-muted)] font-medium">Target Margin:</span>
                      <input
                        type="number"
                        step="1"
                        min="10"
                        max="80"
                        value={targetMargin}
                        onChange={(e) => handleMarginChange(parseFloat(e.target.value) || 35.0)}
                        className="w-14 px-1.5 py-0.5 text-xs font-bold text-[var(--text-primary)] border border-[var(--border-subtle)] rounded bg-[var(--surface-base)] font-mono text-center"
                      />
                      <span className="text-xs text-[var(--text-muted)]">%</span>
                    </div>

                    <button
                      onClick={handleSendToPipeline}
                      disabled={sendToPipelineMutation.isPending}
                      className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-white bg-[var(--accent)] hover:bg-[var(--accent)]/90 rounded-lg shadow-sm transition disabled:opacity-50"
                    >
                      <Send className="w-3.5 h-3.5" />
                      {sendToPipelineMutation.isPending ? 'Sending...' : 'Send to Module 4 Change Pipeline'}
                    </button>
                  </div>
                </div>

                {/* Suggestions Cards Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {pricingMutation.data.map((s: PricingSuggestion) => (
                    <div key={s.item_code} className="p-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-elevated)] flex flex-col justify-between gap-2">
                      <div>
                        <div className="font-medium text-xs text-[var(--text-primary)] truncate">{s.description}</div>
                        <div className="font-mono text-[10px] text-[var(--text-muted)] mt-0.5">Code: {s.item_code}</div>
                      </div>

                      <div className="flex items-center justify-between pt-2 border-t border-[var(--border-subtle)] text-xs">
                        <div>
                          <span className="text-[10px] text-[var(--text-muted)] block">Unit Cost</span>
                          <span className="font-mono text-xs text-[var(--text-secondary)]">${parseFloat(s.unit_cost).toFixed(2)}</span>
                        </div>
                        <div className="text-center">
                          <span className="text-[10px] text-[var(--text-muted)] block">Current</span>
                          <span className="font-mono text-xs text-[var(--text-muted)]">${s.current_price}</span>
                        </div>
                        <ArrowRight className="w-3 h-3 text-[var(--text-muted)]" />
                        <div className="text-right">
                          <span className="text-[10px] text-[var(--text-muted)] block">Suggested ({s.suggested_margin_pct}%)</span>
                          <span className="font-mono font-bold text-xs text-[var(--accent)]">${s.suggested_price}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
};
