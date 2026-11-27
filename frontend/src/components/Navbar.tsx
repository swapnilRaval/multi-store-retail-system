import React from 'react';
import { Store as StoreIcon, Calendar, Activity, RefreshCw } from 'lucide-react';
import { Store } from '../types';

export type TabType = 'daily' | 'transactions' | 'price-list' | 'pipeline' | 'accounts' | 'invoices' | 'ask-stores' | 'styleguide';

interface NavbarProps {
  stores: Store[];
  selectedStore: string;
  onSelectStore: (storeId: string) => void;
  availableDates: string[];
  selectedDate: string;
  onSelectDate: (date: string) => void;
  lastUpdated: string | null;
  isFetching: boolean;
  activeTab: TabType;
  onSelectTab: (tab: TabType) => void;
  onManualRefresh: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  stores,
  selectedStore,
  onSelectStore,
  availableDates,
  selectedDate,
  onSelectDate,
  lastUpdated,
  isFetching,
  activeTab,
  onSelectTab,
  onManualRefresh,
}) => {
  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between py-3 gap-3">
          {/* Logo & Navigation Tabs */}
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-lg bg-emerald-600 flex items-center justify-center text-white font-bold text-lg shadow-sm">
                B
              </div>
              <div>
                <h1 className="text-base font-bold text-slate-900 leading-tight">Brightleaf Market</h1>
                <p className="text-xs text-slate-500">Retail Operations & Replay</p>
              </div>
            </div>

            <nav className="flex items-center space-x-1 border-l border-slate-200 pl-6 overflow-x-auto">
              <button
                onClick={() => onSelectTab('daily')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap ${
                  activeTab === 'daily'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                Daily View
              </button>
              <button
                onClick={() => onSelectTab('transactions')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap ${
                  activeTab === 'transactions'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                Transactions
              </button>
              <button
                onClick={() => onSelectTab('price-list')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap ${
                  activeTab === 'price-list'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                Price List
              </button>
              <button
                onClick={() => onSelectTab('pipeline')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap ${
                  activeTab === 'pipeline'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                Change Pipeline
              </button>
              <button
                onClick={() => onSelectTab('accounts')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap ${
                  activeTab === 'accounts'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                Business Accounts
              </button>
              <button
                onClick={() => onSelectTab('invoices')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap flex items-center gap-1 ${
                  activeTab === 'invoices'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                <span>Invoice Capture (5A)</span>
              </button>
              <button
                onClick={() => onSelectTab('ask-stores')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap flex items-center gap-1 ${
                  activeTab === 'ask-stores'
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                }`}
              >
                <span>Ask Stores (5B)</span>
              </button>
              <button
                onClick={() => onSelectTab('styleguide')}
                className={`px-3 py-1.5 text-xs font-semibold rounded-md transition whitespace-nowrap flex items-center gap-1 border ${
                  activeTab === 'styleguide'
                    ? 'bg-indigo-600 text-white border-indigo-600 shadow-sm'
                    : 'text-indigo-600 hover:text-indigo-800 bg-indigo-50 border-indigo-200'
                }`}
              >
                <span>Style Guide (Phase 3.5)</span>
              </button>
            </nav>
          </div>

          {/* Controls: Store, Date, Live Refresh Indicator */}
          <div className="flex flex-wrap items-center gap-3">
            {/* Store Selector */}
            <div className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1 text-sm">
              <StoreIcon className="w-4 h-4 text-slate-500" />
              <select
                value={selectedStore}
                onChange={(e) => onSelectStore(e.target.value)}
                className="bg-transparent text-slate-800 font-medium focus:outline-none cursor-pointer text-sm"
              >
                {stores.map((s) => (
                  <option key={s.store_id} value={s.store_id}>
                    {s.store_id} - {s.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Date Selector */}
            <div className="flex items-center gap-1.5 bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1 text-sm">
              <Calendar className="w-4 h-4 text-slate-500" />
              <select
                value={selectedDate}
                onChange={(e) => onSelectDate(e.target.value)}
                className="bg-transparent text-slate-800 font-medium focus:outline-none cursor-pointer text-sm"
              >
                {availableDates.length === 0 ? (
                  <option value={selectedDate}>{selectedDate || 'No dates'}</option>
                ) : (
                  availableDates.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))
                )}
              </select>
            </div>

            {/* Live Refresh Status Pill */}
            <div className="flex items-center gap-2 pl-2">
              <button
                onClick={onManualRefresh}
                title="Refresh live data now"
                className="flex items-center gap-2 px-3 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-medium transition"
              >
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                </span>
                <span className="hidden sm:inline">Live</span>
                <RefreshCw className={`w-3.5 h-3.5 text-slate-500 ${isFetching ? 'animate-spin text-emerald-600' : ''}`} />
              </button>

              {lastUpdated && (
                <span className="text-xs text-slate-400 hidden lg:inline">
                  Updated: {new Date(lastUpdated).toLocaleTimeString()}
                </span>
              )}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
