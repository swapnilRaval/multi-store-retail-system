import React, { useEffect, useState } from 'react';
import { Command } from 'cmdk';
import {
  Search,
  LayoutDashboard,
  Receipt,
  Scale,
  Tag,
  FileSpreadsheet,
  Building2,
  FileText,
  Sparkles,
  Store as StoreIcon,
  Calendar,
} from 'lucide-react';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: string) => void;
  onSelectStore?: (storeId: string) => void;
  onSelectDate?: (date: string) => void;
  stores?: Array<{ store_id: string; name: string }>;
  dates?: string[];
  selectedStore?: string;
  selectedDate?: string;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  isOpen,
  onClose,
  onNavigate,
  onSelectStore,
  onSelectDate,
  stores = [],
  dates = [],
  selectedStore,
  selectedDate,
}) => {
  const [search, setSearch] = useState('');

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        if (isOpen) onClose();
        else onClose(); // parent handles toggle
      }
    };
    document.addEventListener('keydown', down);
    return () => document.removeEventListener('keydown', down);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh] px-4">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/60 backdrop-blur-sm transition-opacity"
        onClick={onClose}
      />

      <div className="relative w-full max-w-xl bg-[var(--surface-base)] border border-[var(--border-strong)] rounded-xl shadow-2xl overflow-hidden z-10 text-[var(--text-primary)]">
        <Command
          className="w-full"
          value={search}
          onValueChange={setSearch}
        >
          {/* Search Input Bar */}
          <div className="flex items-center gap-3 px-4 py-3 border-b border-[var(--border-subtle)] bg-[var(--surface-elevated)]">
            <Search className="w-4 h-4 text-[var(--text-muted)]" />
            <Command.Input
              autoFocus
              placeholder="Type a command, screen name, store, or date..."
              className="w-full bg-transparent text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:outline-none"
            />
            <kbd className="px-1.5 py-0.5 text-[10px] font-mono text-[var(--text-muted)] bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded">
              ESC
            </kbd>
          </div>

          <Command.List className="max-h-80 overflow-y-auto p-2 text-xs">
            <Command.Empty className="py-6 text-center text-xs text-[var(--text-muted)]">
              No results found for "{search}"
            </Command.Empty>

            {/* Navigation Group */}
            <Command.Group heading="Navigation" className="text-[var(--text-muted)] font-semibold text-[10px] uppercase tracking-wider px-2 py-1">
              <Command.Item
                onSelect={() => { onNavigate('daily'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <LayoutDashboard className="w-4 h-4 text-[var(--accent)]" />
                <span>Daily Operations Dashboard</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('transactions'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <Receipt className="w-4 h-4 text-[var(--accent)]" />
                <span>Transaction Log & Search</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('reconciliation'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <Scale className="w-4 h-4 text-[var(--accent)]" />
                <span>End-of-Day Reconciliation</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('price-list'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <Tag className="w-4 h-4 text-[var(--accent)]" />
                <span>Price List Management</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('pipeline'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <FileSpreadsheet className="w-4 h-4 text-[var(--accent)]" />
                <span>Change Pipeline & In-Store Sync</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('accounts'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <Building2 className="w-4 h-4 text-[var(--accent)]" />
                <span>Business Accounts & Statements</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('invoices'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <FileText className="w-4 h-4 text-[var(--accent)]" />
                <span>AI Invoice Capture (Module 5A)</span>
              </Command.Item>
              <Command.Item
                onSelect={() => { onNavigate('ask-stores'); onClose(); }}
                className="flex items-center gap-2.5 px-2.5 py-2 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/15 aria-selected:text-[var(--accent)]"
              >
                <Sparkles className="w-4 h-4 text-[var(--accent)]" />
                <span>Ask Your Stores Natural Query (Module 5B)</span>
              </Command.Item>
            </Command.Group>

            {/* Store Switcher */}
            {stores.length > 0 && onSelectStore && (
              <Command.Group heading="Switch Active Store" className="text-[var(--text-muted)] font-semibold text-[10px] uppercase tracking-wider px-2 py-1 mt-2">
                {stores.map((st) => (
                  <Command.Item
                    key={st.store_id}
                    onSelect={() => { onSelectStore(st.store_id); onClose(); }}
                    className="flex items-center justify-between px-2.5 py-1.5 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/10"
                  >
                    <div className="flex items-center gap-2">
                      <StoreIcon className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                      <span>{st.name} ({st.store_id})</span>
                    </div>
                    {selectedStore === st.store_id && (
                      <span className="text-[10px] font-mono text-emerald-500 font-medium">ACTIVE</span>
                    )}
                  </Command.Item>
                ))}
              </Command.Group>
            )}

            {/* Dates */}
            {dates.length > 0 && onSelectDate && (
              <Command.Group heading="Jump to Business Date" className="text-[var(--text-muted)] font-semibold text-[10px] uppercase tracking-wider px-2 py-1 mt-2">
                {dates.slice(0, 5).map((d) => (
                  <Command.Item
                    key={d}
                    onSelect={() => { onSelectDate(d); onClose(); }}
                    className="flex items-center justify-between px-2.5 py-1.5 rounded-md cursor-pointer hover:bg-[var(--surface-hover)] text-[var(--text-primary)] aria-selected:bg-[var(--accent)]/10"
                  >
                    <div className="flex items-center gap-2 font-mono">
                      <Calendar className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                      <span>{d}</span>
                    </div>
                    {selectedDate === d && (
                      <span className="text-[10px] font-mono text-[var(--accent)] font-medium">SELECTED</span>
                    )}
                  </Command.Item>
                ))}
              </Command.Group>
            )}
          </Command.List>

          <div className="px-4 py-2 border-t border-[var(--border-subtle)] bg-[var(--surface-elevated)] flex items-center justify-between text-[11px] text-[var(--text-muted)]">
            <span>Navigate with <kbd className="px-1 py-0.5 font-mono bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded">↑</kbd> <kbd className="px-1 py-0.5 font-mono bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded">↓</kbd></span>
            <span>Select with <kbd className="px-1 py-0.5 font-mono bg-[var(--surface-base)] border border-[var(--border-subtle)] rounded">↵</kbd></span>
          </div>
        </Command>
      </div>
    </div>
  );
};
