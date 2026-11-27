import React from 'react';
import {
  LayoutDashboard,
  Receipt,
  Scale,
  Tag,
  FileSpreadsheet,
  Building2,
  FileText,
  Sparkles,
  Store as StoreIcon,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { Store } from '../types';

export type NavTabType =
  | 'daily'
  | 'transactions'
  | 'reconciliation'
  | 'price-list'
  | 'pipeline'
  | 'accounts'
  | 'invoices'
  | 'ask-stores';

interface SidebarProps {
  activeTab: NavTabType;
  onSelectTab: (tab: NavTabType) => void;
  stores: Store[];
  selectedStore: string;
  onSelectStore: (storeId: string) => void;
  isCollapsed: boolean;
  onToggleCollapse: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  stores,
  selectedStore,
  onSelectStore,
  isCollapsed,
  onToggleCollapse,
}) => {
  const navItems = [
    { id: 'daily' as NavTabType, label: 'Dashboard', icon: LayoutDashboard },
    { id: 'transactions' as NavTabType, label: 'Transactions', icon: Receipt },
    { id: 'reconciliation' as NavTabType, label: 'Reconciliation', icon: Scale },
    { id: 'price-list' as NavTabType, label: 'Price Lists', icon: Tag },
    { id: 'pipeline' as NavTabType, label: 'Change Pipeline', icon: FileSpreadsheet },
    { id: 'accounts' as NavTabType, label: 'House Accounts', icon: Building2 },
    { id: 'invoices' as NavTabType, label: 'Invoice Capture', icon: FileText, isAI: true, badge: '5A' },
    { id: 'ask-stores' as NavTabType, label: 'Ask Your Stores', icon: Sparkles, isAI: true, badge: '5B' },
  ];

  return (
    <aside
      className={`relative flex flex-col flex-shrink-0 bg-[var(--surface-base)] border-r border-[var(--border-subtle)] transition-all duration-200 z-30 select-none ${
        isCollapsed ? 'w-16' : 'w-64'
      }`}
    >
      {/* App Branding Header */}
      <div className={`h-16 flex items-center border-b border-[var(--border-subtle)] ${
        isCollapsed ? 'justify-center px-2' : 'justify-between px-4'
      }`}>
        {isCollapsed ? (
          <button
            onClick={onToggleCollapse}
            title="Expand sidebar"
            className="w-10 h-10 rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] flex items-center justify-center text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--accent)] hover:bg-[var(--surface-hover)] transition group shadow-sm"
          >
            <div className="w-6 h-6 rounded bg-[var(--accent)] text-white font-bold text-xs flex items-center justify-center shadow-sm group-hover:hidden">
              B
            </div>
            <ChevronRight className="w-4 h-4 hidden group-hover:block text-[var(--accent)]" />
          </button>
        ) : (
          <>
            <div className="flex items-center gap-3 overflow-hidden">
              <div className="w-8 h-8 rounded-lg bg-[var(--accent)] flex items-center justify-center text-white font-bold text-sm shadow-md shadow-indigo-600/30 flex-shrink-0">
                B
              </div>
              <div className="overflow-hidden leading-tight">
                <span className="text-sm font-bold tracking-tight text-[var(--text-primary)] block truncate">
                  Brightleaf
                </span>
                <span className="text-[10px] font-mono text-[var(--text-muted)] tracking-wider uppercase block">
                  Store Operations
                </span>
              </div>
            </div>

            {/* Collapse Toggle */}
            <button
              onClick={onToggleCollapse}
              title="Collapse sidebar"
              className="p-1.5 rounded-md text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)] transition"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          </>
        )}
      </div>

      {/* Store Switcher */}
      <div className="p-3 border-b border-[var(--border-subtle)]">
        {isCollapsed ? (
          <div
            title={`Store: ${selectedStore}`}
            className="w-10 h-10 mx-auto rounded-lg bg-[var(--surface-elevated)] border border-[var(--border-subtle)] flex items-center justify-center text-xs font-mono font-bold text-[var(--accent)]"
          >
            {selectedStore}
          </div>
        ) : (
          <div className="space-y-1">
            <label className="text-[10px] uppercase font-mono font-medium text-[var(--text-muted)] px-1 block">
              Active Store
            </label>
            <div className="relative">
              <StoreIcon className="w-3.5 h-3.5 text-[var(--text-muted)] absolute left-2.5 top-2.5 pointer-events-none" />
              <select
                value={selectedStore}
                onChange={(e) => onSelectStore(e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 text-xs font-medium bg-[var(--surface-elevated)] border border-[var(--border-subtle)] rounded-md text-[var(--text-primary)] hover:border-[var(--border-strong)] focus:outline-none focus:border-[var(--accent)] cursor-pointer transition"
              >
                {stores.map((s) => (
                  <option key={s.store_id} value={s.store_id} className="bg-[var(--surface-base)] text-[var(--text-primary)]">
                    {s.store_id} - {s.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}
      </div>

      {/* Primary Navigation Items */}
      <nav className="flex-1 overflow-y-auto p-2 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;

          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              title={isCollapsed ? item.label : undefined}
              className={`flex items-center transition-colors duration-150 ${
                isCollapsed
                  ? 'w-10 h-10 mx-auto justify-center rounded-lg'
                  : 'w-full gap-3 px-3 py-2 rounded-md text-left text-xs font-medium'
              } ${
                isActive
                  ? isCollapsed
                    ? 'bg-[var(--accent)]/20 text-[var(--accent)] border border-[var(--accent)]/40 font-semibold shadow-sm'
                    : 'bg-[var(--accent)]/15 text-[var(--text-primary)] border-l-2 border-[var(--accent)] font-semibold'
                  : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--surface-hover)]'
              }`}
            >
              <Icon
                className={`w-4 h-4 flex-shrink-0 transition-colors ${
                  item.isAI
                    ? isActive
                      ? 'text-[var(--accent)]'
                      : 'text-[var(--accent)]/80'
                    : isActive
                    ? 'text-[var(--accent)]'
                    : 'text-[var(--text-secondary)]'
                }`}
              />
              {!isCollapsed && (
                <div className="flex-1 flex items-center justify-between overflow-hidden">
                  <span className="truncate">{item.label}</span>
                  {item.badge && (
                    <span
                      className={`text-[10px] font-mono px-1.5 py-0.2 rounded ${
                        item.isAI
                          ? 'bg-indigo-500/15 text-[var(--accent)] border border-indigo-500/30'
                          : 'bg-[var(--surface-elevated)] text-[var(--text-muted)] border border-[var(--border-subtle)]'
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </div>
              )}
            </button>
          );
        })}
      </nav>

      {/* Sidebar Footer */}
      <div className="p-3 border-t border-[var(--border-subtle)] text-[11px] text-[var(--text-muted)]">
        {!isCollapsed ? (
          <div className="flex items-center justify-between font-mono text-[10px]">
            <span>Brightleaf v2.5</span>
            <span className="text-emerald-500 font-semibold">● Hub Ready</span>
          </div>
        ) : (
          <div className="text-center font-mono text-[10px] text-emerald-500">●</div>
        )}
      </div>
    </aside>
  );
};
