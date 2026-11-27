import React from 'react';
import {
  Calendar,
  Search,
  Sun,
  Moon,
  RefreshCw,
} from 'lucide-react';
import { LiveIndicator } from './ui';
import { NavTabType } from './Sidebar';

interface TopbarProps {
  activeTab: NavTabType;
  selectedStore: string;
  selectedDate: string;
  availableDates: string[];
  onSelectDate: (date: string) => void;
  lastUpdated: string | null;
  isFetching: boolean;
  onManualRefresh: () => void;
  onOpenCommandPalette: () => void;
  isDarkMode: boolean;
  onToggleDarkMode: () => void;
}

const tabTitles: Record<NavTabType, { title: string; subtitle: string }> = {
  daily: { title: 'Daily Operations', subtitle: 'Live in-store transaction totals, sales by hour & exceptions' },
  transactions: { title: 'Transaction Explorer', subtitle: 'Search and inspect itemized digital receipts across registers' },
  reconciliation: { title: 'End-of-Day Reconciliation', subtitle: 'Computed vs. hub-reported summary variance analysis' },
  'price-list': { title: 'Price List Management', subtitle: 'Direct catalog sync and single/bulk price modifications' },
  pipeline: { title: 'Change Pipeline', subtitle: 'In-store XML exchange lifecycle, ACKs, rejections and resends' },
  accounts: { title: 'House Business Accounts', subtitle: 'Customer ledgers, credit limits, and monthly statements' },
  invoices: { title: 'AI Invoice Capture (Module 5A)', subtitle: 'Automated invoice extraction, zero-LLM math verification & retail margins' },
  'ask-stores': { title: 'Ask Your Stores (Module 5B)', subtitle: 'Natural-language analytics over audited store query functions' },
  styleguide: { title: 'CRM Design System', subtitle: 'Linear-grade visual language tokens, components and typography' },
};

export const Topbar: React.FC<TopbarProps> = ({
  activeTab,
  selectedStore,
  selectedDate,
  availableDates,
  onSelectDate,
  lastUpdated,
  isFetching,
  onManualRefresh,
  onOpenCommandPalette,
  isDarkMode,
  onToggleDarkMode,
}) => {
  const currentTabInfo = tabTitles[activeTab] || { title: 'Dashboard', subtitle: '' };

  return (
    <header className="h-16 flex-shrink-0 bg-[var(--surface-base)] border-b border-[var(--border-subtle)] flex items-center justify-between px-4 sm:px-6 z-20">
      {/* Left: Breadcrumb / Screen Title */}
      <div className="flex items-center gap-3 overflow-hidden">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono text-[var(--accent)] font-semibold">{selectedStore}</span>
            <span className="text-[var(--text-muted)]">•</span>
            <h1 className="text-sm font-semibold tracking-tight text-[var(--text-primary)] truncate">
              {currentTabInfo.title}
            </h1>
          </div>
          <p className="text-[11px] text-[var(--text-muted)] hidden md:block truncate">
            {currentTabInfo.subtitle}
          </p>
        </div>
      </div>

      {/* Right Controls: Command Palette, Date Picker, Live Indicator, Theme Toggle */}
      <div className="flex items-center gap-2.5 sm:gap-3 flex-shrink-0">
        {/* Command Palette Trigger */}
        <button
          onClick={onOpenCommandPalette}
          className="hidden sm:flex items-center gap-2 px-2.5 py-1.5 rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--border-strong)] transition"
        >
          <Search className="w-3.5 h-3.5" />
          <span className="text-[11px]">Quick Jump</span>
          <kbd className="px-1.5 py-0.5 text-[10px] font-mono bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded text-[var(--text-muted)]">
            ⌘K
          </kbd>
        </button>

        {/* Date Selector */}
        {availableDates.length > 0 && (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-xs">
            <Calendar className="w-3.5 h-3.5 text-[var(--text-muted)]" />
            <select
              value={selectedDate}
              onChange={(e) => onSelectDate(e.target.value)}
              className="bg-transparent font-mono text-xs text-[var(--text-primary)] font-medium focus:outline-none cursor-pointer"
            >
              {availableDates.map((d) => (
                <option key={d} value={d} className="bg-[var(--surface-base)] text-[var(--text-primary)] font-mono">
                  {d}
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Live Indicator + Refresh */}
        <div className="flex items-center gap-1">
          <LiveIndicator
            lastUpdated={lastUpdated ? new Date(lastUpdated).toLocaleTimeString() : undefined}
            isFetching={isFetching}
          />
          <button
            onClick={onManualRefresh}
            title="Refresh live data now"
            className="p-1.5 rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isFetching ? 'animate-spin text-emerald-500' : ''}`} />
          </button>
        </div>

        {/* Theme Toggle (Light / Dark) */}
        <button
          onClick={onToggleDarkMode}
          title={isDarkMode ? 'Switch to light mode' : 'Switch to dark mode'}
          className="p-1.5 rounded-md bg-[var(--surface-elevated)] border border-[var(--border-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] transition"
        >
          {isDarkMode ? <Sun className="w-3.5 h-3.5 text-amber-400" /> : <Moon className="w-3.5 h-3.5 text-indigo-500" />}
        </button>
      </div>
    </header>
  );
};
