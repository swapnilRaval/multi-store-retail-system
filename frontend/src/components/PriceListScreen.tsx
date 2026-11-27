import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Search, Tag, Sliders, CheckCircle2, AlertCircle, Edit3, ArrowRight, X, Clock, RefreshCw } from 'lucide-react';
import {
  fetchPriceList,
  previewBulkPriceRule,
  submitPriceChange
} from '../api/client';
import {
  ItemListItem,
  BulkPriceChangePreviewItem,
  PriceChangeItemInput
} from '../types';
import { Card, CardHeader, CardContent } from './ui/Card';
import { Badge } from './ui/Badge';
import { LoadingSkeleton, EmptyState, ErrorAlert } from './Common';

interface PriceListScreenProps {
  selectedStore: string;
  onNavigateToPipeline?: () => void;
}

export const PriceListScreen: React.FC<PriceListScreenProps> = ({
  selectedStore,
  onNavigateToPipeline,
}) => {
  const queryClient = useQueryClient();

  const [search, setSearch] = useState('');
  const [selectedDept, setSelectedDept] = useState('');
  const [activeOnly, setActiveOnly] = useState(true);
  const [page, setPage] = useState(1);

  // Single Item Edit State
  const [editingItem, setEditingItem] = useState<ItemListItem | null>(null);
  const [editPrice, setEditPrice] = useState('');
  const [editDesc, setEditDesc] = useState('');
  const [editActive, setEditActive] = useState(true);
  const [singleEditError, setSingleEditError] = useState<string | null>(null);

  // Bulk Rule Modal State
  const [showBulkModal, setShowBulkModal] = useState(false);
  const [bulkDept, setBulkDept] = useState('');
  const [ruleType, setRuleType] = useState<'PERCENTAGE' | 'FIXED'>('PERCENTAGE');
  const [deltaValue, setDeltaValue] = useState('5.0');
  const [roundingRule, setRoundingRule] = useState<'NONE' | 'NEAREST_99' | 'NEAREST_49' | 'NEAREST_95' | 'ROUND_CENTS'>('NEAREST_99');
  const [previewItems, setPreviewItems] = useState<BulkPriceChangePreviewItem[] | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [submitSuccess, setSubmitSuccess] = useState<string | null>(null);

  // Fetch Items with automatic live refresh polling (every 2 seconds)
  const {
    data: priceList,
    isLoading,
    error,
    refetch,
    isFetching
  } = useQuery({
    queryKey: ['price-list', selectedStore, selectedDept, search, activeOnly, page],
    queryFn: () => fetchPriceList({
      store_id: selectedStore,
      department_code: selectedDept || undefined,
      search: search || undefined,
      active_only: activeOnly,
      page,
      limit: 25,
    }),
    refetchInterval: 2000,
  });

  // Bulk Preview Mutation
  const previewMutation = useMutation({
    mutationFn: () => previewBulkPriceRule({
      store_id: selectedStore,
      department_code: bulkDept || undefined,
      rule_type: ruleType,
      delta: parseFloat(deltaValue) || 0,
      rounding_rule: roundingRule,
    }),
    onSuccess: (data) => {
      setPreviewItems(data.items);
      setPreviewError(null);
    },
    onError: (err: any) => {
      setPreviewError(err.message || 'Failed to generate preview');
    }
  });

  // Submit Price Change Mutation
  const submitMutation = useMutation({
    mutationFn: (items: PriceChangeItemInput[]) => submitPriceChange({
      store_id: selectedStore,
      items,
    }),
    onSuccess: (data) => {
      setSubmitSuccess(`Price change ${data.change_id} successfully emitted to hub inbox! Live in-store synchronization in progress.`);
      setShowBulkModal(false);
      setEditingItem(null);
      setPreviewItems(null);
      setSingleEditError(null);
      queryClient.invalidateQueries({ queryKey: ['price-list'] });
      queryClient.invalidateQueries({ queryKey: ['price-changes'] });
      setTimeout(() => setSubmitSuccess(null), 6000);
    },
    onError: (err: any) => {
      setSingleEditError(err.message || 'Submission failed');
      setPreviewError(err.message || 'Submission failed');
    }
  });

  const handleOpenEdit = (item: ItemListItem) => {
    setEditingItem(item);
    setEditPrice(item.price);
    setEditDesc(item.description || '');
    setEditActive(item.active);
    setSingleEditError(null);
  };

  const handleSingleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingItem) return;

    const parsedPrice = parseFloat(editPrice);
    if (isNaN(parsedPrice) || parsedPrice <= 0) {
      setSingleEditError('Price must be a valid positive number');
      return;
    }

    const items: PriceChangeItemInput[] = [{
      action: editActive !== editingItem.active && !editActive ? 'deactivate' : 'update',
      code: editingItem.item_code,
      variant: editingItem.variant_code,
      description: editDesc,
      price: parsedPrice,
      dept: editingItem.department_code,
      tax_group: editingItem.tax_group,
      min_age: editingItem.min_age,
      unit: editingItem.unit,
      containers: editingItem.containers,
    }];
    submitMutation.mutate(items);
  };

  const handleConfirmBulkSubmit = () => {
    if (!previewItems || previewItems.length === 0) return;
    const items: PriceChangeItemInput[] = previewItems.map((it) => ({
      action: 'update',
      code: it.item_code,
      variant: it.variant_code,
      description: it.description,
      dept: it.department_code,
      price: parseFloat(it.new_price),
    }));
    submitMutation.mutate(items);
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & Header */}
      <Card>
        <div className="p-5 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="p-1.5 rounded-lg bg-[var(--accent)]/10 text-[var(--accent)] border border-[var(--accent)]/20">
                <Tag className="w-4 h-4" />
              </span>
              <h2 className="text-lg font-semibold text-[var(--text-primary)] tracking-tight">
                Price List Management
              </h2>
              <span className="text-xs px-2 py-0.5 rounded font-mono font-medium bg-[var(--surface-elevated)] text-[var(--text-secondary)] border border-[var(--border-subtle)]">
                {selectedStore}
              </span>
            </div>
            <p className="text-xs text-[var(--text-muted)] mt-1.5">
              Direct store catalog synchronization via in-store XML exchange pipeline (Spec §7).
            </p>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              onClick={() => refetch()}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] text-xs font-medium rounded-lg border border-[var(--border-subtle)] transition"
              title="Refresh price list"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin' : ''}`} />
              Sync
            </button>
            {onNavigateToPipeline && (
              <button
                onClick={onNavigateToPipeline}
                className="px-3.5 py-1.5 text-xs font-semibold text-[var(--text-secondary)] hover:text-[var(--text-primary)] bg-[var(--surface-elevated)] hover:bg-[var(--surface-hover)] border border-[var(--border-subtle)] rounded-lg transition"
              >
                Change Pipeline
              </button>
            )}
            <button
              onClick={() => {
                setShowBulkModal(true);
                setPreviewItems(null);
                setPreviewError(null);
              }}
              className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold text-white bg-[var(--accent)] hover:bg-[var(--accent)]/90 rounded-lg shadow-sm transition"
            >
              <Sliders className="w-3.5 h-3.5" />
              Bulk Rule Builder
            </button>
          </div>
        </div>
      </Card>

      {submitSuccess && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-xl flex items-center gap-3 text-emerald-400 text-xs font-medium">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          <span>{submitSuccess}</span>
        </div>
      )}

      {/* Filter Bar */}
      <Card>
        <div className="p-3.5 flex flex-col md:flex-row gap-3 items-center justify-between">
          <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
            {/* Search Box */}
            <div className="relative flex-1 sm:w-64">
              <Search className="w-3.5 h-3.5 text-[var(--text-muted)] absolute left-3 top-2.5" />
              <input
                type="text"
                placeholder="Search code or description..."
                value={search}
                onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                className="w-full pl-8 pr-3 py-1.5 text-xs rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:outline-none focus:border-[var(--accent)] transition"
              />
            </div>

            {/* Department Filter */}
            <select
              value={selectedDept}
              onChange={(e) => { setSelectedDept(e.target.value); setPage(1); }}
              className="px-3 py-1.5 text-xs rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-primary)] font-medium focus:outline-none focus:border-[var(--accent)]"
            >
              <option value="">All Departments</option>
              <option value="10">10 - Packaged Snacks</option>
              <option value="11">11 - Beverages</option>
              <option value="12">12 - Fresh Produce</option>
              <option value="13">13 - Dairy & Refrigerated</option>
              <option value="14">14 - Bakery</option>
              <option value="15">15 - Meat & Seafood</option>
              <option value="20">20 - Household & Cleaning</option>
              <option value="30">30 - Personal Care</option>
              <option value="50">50 - Tobacco</option>
              <option value="51">51 - Alcohol</option>
              <option value="99">99 - General Merchandise</option>
            </select>

            {/* Active Only Toggle */}
            <label className="flex items-center gap-2 text-xs text-[var(--text-secondary)] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={activeOnly}
                onChange={(e) => { setActiveOnly(e.target.checked); setPage(1); }}
                className="rounded border-[var(--border-subtle)] text-[var(--accent)] focus:ring-[var(--accent)] bg-[var(--surface-elevated)]"
              />
              Active only
            </label>
          </div>

          {priceList && (
            <div className="text-[11px] font-mono text-[var(--text-muted)]">
              Showing {priceList.items.length} of {priceList.total} items
            </div>
          )}
        </div>
      </Card>

      {/* Main Items Table */}
      <Card>
        {isLoading ? (
          <LoadingSkeleton rows={6} />
        ) : error ? (
          <div className="p-6">
            <ErrorAlert message="Failed to load price list items" onRetry={() => refetch()} />
          </div>
        ) : !priceList || priceList.items.length === 0 ? (
          <EmptyState
            title="No items found"
            description="No items match your filter criteria. Try adjusting the search term or department filter."
            icon={<Tag className="w-10 h-10 text-[var(--text-muted)] stroke-[1.5]" />}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-[var(--text-secondary)]">
              <thead className="bg-[var(--surface-elevated)] border-b border-[var(--border-subtle)] text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                <tr>
                  <th className="px-4 py-2.5">Item Code</th>
                  <th className="px-3 py-2.5">Var</th>
                  <th className="px-4 py-2.5">Description</th>
                  <th className="px-4 py-2.5">Department</th>
                  <th className="px-3 py-2.5 text-center">Tax</th>
                  <th className="px-3 py-2.5 text-center">Min Age</th>
                  <th className="px-4 py-2.5 text-right">Price</th>
                  <th className="px-4 py-2.5 text-center">Status</th>
                  <th className="px-4 py-2.5 text-center">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {priceList.items.map((it) => (
                  <tr key={`${it.item_code}-${it.variant_code}`} className="hover:bg-[var(--surface-hover)] transition">
                    <td className="px-4 py-2.5 font-mono font-medium text-[var(--text-primary)]">
                      {it.item_code}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[var(--text-muted)]">{it.variant_code}</td>
                    <td className="px-4 py-2.5 text-[var(--text-primary)] font-medium">
                      {it.description}
                    </td>
                    <td className="px-4 py-2.5 text-[var(--text-muted)]">
                      <span className="font-mono font-medium text-[var(--text-secondary)]">{it.department_code}</span>
                      <span className="mx-1">•</span>
                      <span>{it.department_name}</span>
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      <span className="px-1.5 py-0.5 rounded font-mono text-[10px] bg-[var(--surface-elevated)] text-[var(--text-muted)] border border-[var(--border-subtle)]">
                        {it.tax_group || 'T0'}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      {it.min_age && it.min_age > 0 ? (
                        <Badge variant="warning" size="sm" mono>
                          {it.min_age}+
                        </Badge>
                      ) : (
                        <span className="text-[var(--text-muted)]">—</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <div className="font-mono font-semibold text-[var(--text-primary)] text-xs">
                        ${it.price}
                      </div>
                      {it.pending_price && (
                        <div className="text-[10px] text-amber-400 font-mono flex items-center justify-end gap-1 mt-0.5">
                          <span className="inline-block w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse"></span>
                          Sync: ${it.pending_price}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-center">
                      {it.pending_price ? (
                        <Badge variant="warning" size="sm" dot>
                          Syncing Hub
                        </Badge>
                      ) : it.active ? (
                        <Badge variant="success" size="sm" dot>
                          Active
                        </Badge>
                      ) : (
                        <Badge variant="neutral" size="sm">
                          Inactive
                        </Badge>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-center">
                      <button
                        onClick={() => handleOpenEdit(it)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium text-[var(--accent)] hover:text-white bg-[var(--accent)]/10 hover:bg-[var(--accent)] border border-[var(--accent)]/20 rounded-md transition"
                      >
                        <Edit3 className="w-3 h-3" />
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        {priceList && priceList.pages > 1 && (
          <div className="p-3.5 border-t border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
            <div className="text-xs font-mono text-[var(--text-muted)]">
              Page {priceList.page} of {priceList.pages}
            </div>
            <div className="flex items-center gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="px-2.5 py-1 bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] disabled:opacity-40 transition"
              >
                Previous
              </button>
              <button
                disabled={page >= priceList.pages}
                onClick={() => setPage((p) => p + 1)}
                className="px-2.5 py-1 bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] disabled:opacity-40 transition"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </Card>

      {/* Single Item Edit Modal */}
      {editingItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="bg-[var(--surface-base)] rounded-xl max-w-md w-full shadow-2xl border border-[var(--border-strong)] overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="p-4 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
              <div className="flex items-center gap-2">
                <span className="p-1 rounded bg-[var(--accent)]/10 text-[var(--accent)]">
                  <Edit3 className="w-4 h-4" />
                </span>
                <h3 className="text-sm font-semibold text-[var(--text-primary)]">
                  Edit Item Price & Status
                </h3>
              </div>
              <button onClick={() => setEditingItem(null)} className="text-[var(--text-muted)] hover:text-[var(--text-primary)] transition">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSingleSubmit} className="p-5 space-y-4">
              {singleEditError && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-medium flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  <span>{singleEditError}</span>
                </div>
              )}

              {editingItem.pending_price && (
                <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-300 text-xs flex items-center gap-2">
                  <Clock className="w-4 h-4 flex-shrink-0 animate-pulse text-amber-400" />
                  <span>A previous change is currently synchronizing with the hub (${editingItem.pending_price}). New submission will queue atomically.</span>
                </div>
              )}

              <div>
                <label className="block text-[11px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1.5">
                  Item Code & Variant
                </label>
                <div className="font-mono text-xs text-[var(--text-primary)] bg-[var(--surface-elevated)] p-2.5 rounded-lg border border-[var(--border-subtle)] flex items-center justify-between">
                  <span>{editingItem.item_code}</span>
                  <span className="text-[var(--text-muted)]">var: {editingItem.variant_code}</span>
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1.5">
                  Description (Max 24 chars)
                </label>
                <input
                  type="text"
                  maxLength={24}
                  value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  className="w-full px-3 py-2 text-xs rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-primary)] focus:outline-none focus:border-[var(--accent)] transition"
                  required
                />
              </div>

              <div>
                <div className="flex justify-between items-center mb-1.5">
                  <label className="block text-[11px] font-semibold uppercase text-[var(--text-muted)] tracking-wider">
                    Price ($0.01 - $999.99)
                  </label>
                  {editPrice && !isNaN(parseFloat(editPrice)) && (
                    <span className="text-[11px] font-mono font-medium text-[var(--text-muted)]">
                      Delta: {(parseFloat(editPrice) - parseFloat(editingItem.price)) >= 0 ? '+' : ''}
                      {(parseFloat(editPrice) - parseFloat(editingItem.price)).toFixed(2)}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-xs font-mono text-[var(--text-muted)] line-through">
                    ${editingItem.price}
                  </div>
                  <ArrowRight className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                  <div className="relative flex-1">
                    <span className="absolute left-3 top-2 text-xs text-[var(--text-muted)] font-mono">$</span>
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      max="999.99"
                      value={editPrice}
                      onChange={(e) => setEditPrice(e.target.value)}
                      className="w-full pl-7 pr-3 py-1.5 text-xs font-mono font-bold text-[var(--accent)] rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] focus:outline-none focus:border-[var(--accent)] transition"
                      required
                    />
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2 pt-1">
                <input
                  type="checkbox"
                  id="active-toggle"
                  checked={editActive}
                  onChange={(e) => setEditActive(e.target.checked)}
                  className="rounded border-[var(--border-subtle)] text-[var(--accent)] focus:ring-[var(--accent)] bg-[var(--surface-elevated)]"
                />
                <label htmlFor="active-toggle" className="text-xs font-medium text-[var(--text-secondary)] cursor-pointer">
                  Item is Active in Store POS
                </label>
              </div>

              <div className="pt-3 border-t border-[var(--border-subtle)] flex items-center justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setEditingItem(null)}
                  className="px-3.5 py-1.5 text-xs font-medium text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitMutation.isPending}
                  className="px-4 py-1.5 text-xs font-semibold text-white bg-[var(--accent)] hover:bg-[var(--accent)]/90 rounded-lg shadow-sm transition disabled:opacity-50"
                >
                  {submitMutation.isPending ? 'Emitting to Hub Inbox...' : 'Confirm & Send to Hub'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Bulk Rule Builder Modal */}
      {showBulkModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="bg-[var(--surface-base)] rounded-xl max-w-2xl w-full shadow-2xl border border-[var(--border-strong)] overflow-hidden my-8 animate-in fade-in zoom-in-95 duration-150">
            <div className="p-4 border-b border-[var(--border-subtle)] flex items-center justify-between bg-[var(--surface-elevated)]">
              <div>
                <h3 className="text-sm font-semibold text-[var(--text-primary)] flex items-center gap-2">
                  <Sliders className="w-4 h-4 text-[var(--accent)]" />
                  Bulk Price Change Rule Builder
                </h3>
                <p className="text-[11px] text-[var(--text-muted)] mt-0.5">
                  Raise or lower catalog prices by percentage or fixed amount with retail ending rules
                </p>
              </div>
              <button onClick={() => setShowBulkModal(false)} className="text-[var(--text-muted)] hover:text-[var(--text-primary)]">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-4">
              {/* Rule Parameters */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1">
                    Target Department
                  </label>
                  <select
                    value={bulkDept}
                    onChange={(e) => { setBulkDept(e.target.value); setPreviewItems(null); }}
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-primary)] font-medium focus:outline-none focus:border-[var(--accent)]"
                  >
                    <option value="">All Departments (Entire Store)</option>
                    <option value="10">10 - Packaged Snacks</option>
                    <option value="11">11 - Beverages</option>
                    <option value="12">12 - Fresh Produce</option>
                    <option value="13">13 - Dairy & Refrigerated</option>
                    <option value="14">14 - Bakery</option>
                    <option value="15">15 - Meat & Seafood</option>
                    <option value="20">20 - Household & Cleaning</option>
                    <option value="30">30 - Personal Care</option>
                    <option value="50">50 - Tobacco</option>
                    <option value="51">51 - Alcohol</option>
                    <option value="99">99 - General Merchandise</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1">
                    Adjustment Type
                  </label>
                  <select
                    value={ruleType}
                    onChange={(e) => { setRuleType(e.target.value as any); setPreviewItems(null); }}
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-primary)] font-medium focus:outline-none focus:border-[var(--accent)]"
                  >
                    <option value="PERCENTAGE">Percentage Delta (+/- %)</option>
                    <option value="FIXED">Fixed Amount (+/- $)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1">
                    Delta Value ({ruleType === 'PERCENTAGE' ? '%' : '$'})
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    value={deltaValue}
                    onChange={(e) => { setDeltaValue(e.target.value); setPreviewItems(null); }}
                    placeholder="e.g. 5.0 for +5% or -0.50"
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-primary)] font-mono focus:outline-none focus:border-[var(--accent)]"
                  />
                  <p className="text-[10px] text-[var(--text-muted)] mt-1">Positive for price increase, negative for discount</p>
                </div>

                <div>
                  <label className="block text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider mb-1">
                    Price Ending / Rounding
                  </label>
                  <select
                    value={roundingRule}
                    onChange={(e) => { setRoundingRule(e.target.value as any); setPreviewItems(null); }}
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-primary)] font-medium focus:outline-none focus:border-[var(--accent)]"
                  >
                    <option value="NEAREST_99">Nearest .99 (e.g. $4.99)</option>
                    <option value="NEAREST_49">Nearest .49 (e.g. $4.49)</option>
                    <option value="NEAREST_95">Nearest .95 (e.g. $4.95)</option>
                    <option value="ROUND_CENTS">Whole Dollar (.00)</option>
                    <option value="NONE">Standard Exact Cents (.01)</option>
                  </select>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex items-center justify-between pt-1">
                <button
                  type="button"
                  onClick={() => previewMutation.mutate()}
                  disabled={previewMutation.isPending}
                  className="px-3.5 py-1.5 text-xs font-semibold text-[var(--accent)] bg-[var(--accent)]/10 hover:bg-[var(--accent)]/20 border border-[var(--accent)]/20 rounded-lg transition"
                >
                  {previewMutation.isPending ? 'Generating Preview...' : 'Generate Preview Table'}
                </button>

                {previewItems && (
                  <span className="text-[11px] font-mono font-medium text-[var(--text-secondary)] bg-[var(--surface-elevated)] px-2.5 py-1 rounded border border-[var(--border-subtle)]">
                    {previewItems.length} items affected
                  </span>
                )}
              </div>

              {previewError && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-medium flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  {previewError}
                </div>
              )}

              {/* Preview Table */}
              {previewItems && (
                <div className="border border-[var(--border-subtle)] rounded-lg overflow-hidden mt-3">
                  <div className="bg-[var(--surface-elevated)] px-3 py-2 text-[10px] font-semibold uppercase text-[var(--text-muted)] tracking-wider flex justify-between">
                    <span>Impact Preview</span>
                    <span>Old Price → New Price (Delta)</span>
                  </div>
                  <div className="max-h-60 overflow-y-auto divide-y divide-[var(--border-subtle)] font-mono text-xs">
                    {previewItems.map((it) => (
                      <div key={`${it.item_code}-${it.variant_code}`} className="px-3 py-2 flex items-center justify-between hover:bg-[var(--surface-hover)]">
                        <div>
                          <div className="font-medium text-[var(--text-primary)]">{it.item_code}</div>
                          <div className="font-sans text-[11px] text-[var(--text-muted)]">{it.description}</div>
                        </div>
                        <div className="text-right">
                          <span className="text-[var(--text-muted)] line-through mr-2">${it.old_price}</span>
                          <ArrowRight className="inline w-3 h-3 text-[var(--text-muted)] mx-1" />
                          <span className="font-bold text-[var(--accent)]">${it.new_price}</span>
                          <span className="ml-2 px-1.5 py-0.5 rounded text-[10px] bg-[var(--surface-elevated)] text-[var(--text-secondary)]">
                            {it.delta}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Safe Change Pipeline notice */}
              <div className="bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-lg p-3 text-xs text-[var(--text-muted)] flex items-start gap-2.5">
                <Clock className="w-4 h-4 text-[var(--accent)] flex-shrink-0 mt-0.5" />
                <div>
                  <strong className="text-[var(--text-secondary)]">Safe Change Pipeline:</strong> Atomically writes an XML change file in <code>data_package/inbox/</code> and logs status <strong>PENDING</strong> in PostgreSQL. Duplicate re-sending is blocked across restarts.
                </div>
              </div>

              {/* Modal Footer */}
              <div className="pt-3 border-t border-[var(--border-subtle)] flex items-center justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setShowBulkModal(false)}
                  className="px-3.5 py-1.5 text-xs font-medium text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={!previewItems || previewItems.length === 0 || submitMutation.isPending}
                  onClick={handleConfirmBulkSubmit}
                  className="px-4 py-1.5 text-xs font-semibold text-white bg-[var(--accent)] hover:bg-[var(--accent)]/90 rounded-lg shadow-sm transition disabled:opacity-50"
                >
                  {submitMutation.isPending ? 'Sending to Inbox...' : `Confirm & Send ${previewItems ? previewItems.length : 0} Changes`}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
