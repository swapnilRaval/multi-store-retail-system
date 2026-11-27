import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  fetchStores,
  fetchStoreDates,
  fetchLatestStoreDate,
  fetchHeadlineFigures,
  fetchSalesByHour,
  fetchTendersBreakdown,
  fetchDepartmentsBreakdown,
  fetchWatchList,
  fetchTransactionDetail,
} from './api/client';
import { Sidebar, NavTabType } from './components/Sidebar';
import { Topbar } from './components/Topbar';
import { HeadlineCards } from './components/HeadlineCards';
import { SalesChart } from './components/SalesChart';
import { TendersPanel } from './components/TendersPanel';
import { DepartmentsPanel } from './components/DepartmentsPanel';
import { WatchListPanel } from './components/WatchListPanel';
import { TransactionsScreen } from './components/TransactionsScreen';
import { TransactionDetailModal } from './components/TransactionDetailModal';
import { ReconciliationScreen } from './components/ReconciliationScreen';
import { PriceListScreen } from './components/PriceListScreen';
import { ChangePipelineScreen } from './components/ChangePipelineScreen';
import { BusinessAccountsScreen } from './components/BusinessAccountsScreen';
import { InvoiceCaptureScreen } from './components/InvoiceCaptureScreen';
import { AskStoresScreen } from './components/AskStoresScreen';
import { StyleGuideScreen } from './components/StyleGuideScreen';
import { CommandPalette } from './components/ui/CommandPalette';
import { ErrorAlert } from './components/Common';

export const tabToPath: Record<NavTabType, string> = {
  daily: '/dashboard',
  transactions: '/transactions',
  reconciliation: '/reconciliation',
  'price-list': '/price-list',
  pipeline: '/pipeline',
  accounts: '/accounts',
  invoices: '/invoices',
  'ask-stores': '/ask-stores',
  styleguide: '/styleguide',
};

export const pathToTab = (pathname: string): NavTabType => {
  const clean = pathname.replace(/\/+$/, '') || '/';
  switch (clean) {
    case '/transactions':
      return 'transactions';
    case '/reconciliation':
      return 'reconciliation';
    case '/price-list':
      return 'price-list';
    case '/pipeline':
      return 'pipeline';
    case '/accounts':
      return 'accounts';
    case '/invoices':
      return 'invoices';
    case '/ask-stores':
      return 'ask-stores';
    case '/styleguide':
      return 'styleguide';
    case '/dashboard':
    case '/':
    default:
      return 'daily';
  }
};

export const App: React.FC = () => {
  const queryClient = useQueryClient();
  const location = useLocation();
  const navigate = useNavigate();

  // Route-based active tab derivation
  const activeTab = pathToTab(location.pathname);

  // Normalize root path '/' to '/dashboard' for clear URL display
  useEffect(() => {
    if (location.pathname === '/') {
      navigate('/dashboard', { replace: true });
    }
  }, [location.pathname, navigate]);

  const [selectedStore, setSelectedStore] = useState<string>('BL01');
  const [selectedDate, setSelectedDate] = useState<string>('');
  const [watchListPage, setWatchListPage] = useState<number>(1);
  const [selectedTxId, setSelectedTxId] = useState<number | null>(null);

  // Shell State: Sidebar collapse & Command palette & Dark mode with localStorage persistence
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(() => {
    return typeof window !== 'undefined' && window.innerWidth < 1024;
  });
  const [isCommandOpen, setIsCommandOpen] = useState<boolean>(false);
  const [isDarkMode, setIsDarkMode] = useState<boolean>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('theme');
      if (saved) return saved === 'dark';
    }
    return true;
  });

  // Toggle Dark/Light class on html element and persist
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
      document.documentElement.classList.remove('light');
      localStorage.setItem('theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      document.documentElement.classList.add('light');
      localStorage.setItem('theme', 'light');
    }
  }, [isDarkMode]);

  // Handle responsive sidebar on resize
  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth < 1024) {
        setIsSidebarCollapsed(true);
      }
    };
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const handleNavigate = (tab: NavTabType) => {
    const targetPath = tabToPath[tab] || '/dashboard';
    if (location.pathname !== targetPath) {
      navigate(targetPath);
    }
    setWatchListPage(1);
  };

  // 1. Fetch available stores
  const { data: stores = [] } = useQuery({
    queryKey: ['stores'],
    queryFn: fetchStores,
  });

  // 2. Initial store & date resolution
  const { data: latestInfo } = useQuery({
    queryKey: ['latest-store-date'],
    queryFn: fetchLatestStoreDate,
  });

  useEffect(() => {
    if (latestInfo) {
      if (!selectedStore && latestInfo.store_id) {
        setSelectedStore(latestInfo.store_id);
      }
      if (!selectedDate && latestInfo.business_date) {
        setSelectedDate(latestInfo.business_date);
      }
    }
  }, [latestInfo]);

  // 3. Fetch dates for selected store
  const { data: availableDates = [] } = useQuery({
    queryKey: ['store-dates', selectedStore],
    queryFn: () => fetchStoreDates(selectedStore),
    enabled: !!selectedStore,
  });

  useEffect(() => {
    if (availableDates.length > 0 && (!selectedDate || !availableDates.includes(selectedDate))) {
      setSelectedDate(availableDates[0]);
    }
  }, [availableDates]);

  // Live Refresh polling interval (3 seconds)
  const POLL_INTERVAL = 3000;

  // 4. Headline Figures Query
  const {
    data: headline,
    isLoading: headlineLoading,
    error: headlineError,
    dataUpdatedAt: headlineUpdatedAt,
    isFetching,
  } = useQuery({
    queryKey: ['headline', selectedStore, selectedDate],
    queryFn: () => fetchHeadlineFigures(selectedStore, selectedDate),
    enabled: !!selectedStore && !!selectedDate,
    refetchInterval: POLL_INTERVAL,
  });

  // 5. Sales by Hour Query
  const {
    data: salesByHour,
    isLoading: salesLoading,
  } = useQuery({
    queryKey: ['sales-by-hour', selectedStore, selectedDate],
    queryFn: () => fetchSalesByHour(selectedStore, selectedDate),
    enabled: !!selectedStore && !!selectedDate,
    refetchInterval: POLL_INTERVAL,
  });

  // 6. Tenders Breakdown Query
  const {
    data: tenders,
    isLoading: tendersLoading,
  } = useQuery({
    queryKey: ['tenders', selectedStore, selectedDate],
    queryFn: () => fetchTendersBreakdown(selectedStore, selectedDate),
    enabled: !!selectedStore && !!selectedDate,
    refetchInterval: POLL_INTERVAL,
  });

  // 7. Departments Breakdown Query
  const {
    data: departments,
    isLoading: departmentsLoading,
  } = useQuery({
    queryKey: ['departments', selectedStore, selectedDate],
    queryFn: () => fetchDepartmentsBreakdown(selectedStore, selectedDate),
    enabled: !!selectedStore && !!selectedDate,
    refetchInterval: POLL_INTERVAL,
  });

  // 8. Watch List Query
  const {
    data: watchList,
    isLoading: watchListLoading,
  } = useQuery({
    queryKey: ['watch-list', selectedStore, selectedDate, watchListPage],
    queryFn: () => fetchWatchList(selectedStore, selectedDate, watchListPage, 15),
    enabled: !!selectedStore && !!selectedDate,
    refetchInterval: POLL_INTERVAL,
  });

  // 9. Selected Transaction Detail Query
  const { data: txDetail } = useQuery({
    queryKey: ['transaction-detail', selectedTxId],
    queryFn: () => (selectedTxId ? fetchTransactionDetail(selectedTxId) : null),
    enabled: !!selectedTxId,
  });

  const handleManualRefresh = () => {
    queryClient.invalidateQueries();
  };

  const lastUpdatedIso = headlineUpdatedAt ? new Date(headlineUpdatedAt).toISOString() : null;

  return (
    <div className="min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)] flex antialiased">
      {/* 1. Persistent Collapsible Left Sidebar */}
      <Sidebar
        activeTab={activeTab}
        onSelectTab={handleNavigate}
        stores={stores}
        selectedStore={selectedStore}
        onSelectStore={(id) => {
          setSelectedStore(id);
          setWatchListPage(1);
        }}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
      />

      {/* 2. Main Content Shell */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Consistent Global Topbar across all pages */}
        <Topbar
          activeTab={activeTab}
          selectedStore={selectedStore}
          selectedDate={selectedDate}
          availableDates={availableDates}
          onSelectDate={(d) => {
            setSelectedDate(d);
            setWatchListPage(1);
          }}
          lastUpdated={lastUpdatedIso}
          isFetching={isFetching}
          onManualRefresh={handleManualRefresh}
          onOpenCommandPalette={() => setIsCommandOpen(true)}
          isDarkMode={isDarkMode}
          onToggleDarkMode={() => setIsDarkMode(!isDarkMode)}
        />

        {/* 3. Page Content Area (Full Fluid Width - Side Spacing Cleared) */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6 w-full">
          {activeTab === 'daily' ? (
            <>
              {/* Headline Figures Cards */}
              {headlineError && (
                <ErrorAlert
                  message={`Error loading dashboard: ${(headlineError as Error).message}`}
                  onRetry={handleManualRefresh}
                />
              )}

              <HeadlineCards data={headline} isLoading={headlineLoading} />

              {/* Middle Section: Sales By Hour Chart & Tenders Breakdown */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2">
                  <SalesChart data={salesByHour} isLoading={salesLoading} />
                </div>
                <div className="lg:col-span-1">
                  <TendersPanel data={tenders} isLoading={tendersLoading} />
                </div>
              </div>

              {/* Bottom Section: Departments Breakdown & Watch List */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-1">
                  <DepartmentsPanel data={departments} isLoading={departmentsLoading} />
                </div>
                <div className="lg:col-span-2">
                  <WatchListPanel
                    data={watchList}
                    isLoading={watchListLoading}
                    page={watchListPage}
                    onPageChange={setWatchListPage}
                    onSelectTransaction={(id) => setSelectedTxId(id)}
                  />
                </div>
              </div>
            </>
          ) : activeTab === 'transactions' ? (
            <TransactionsScreen
              stores={stores}
              selectedStore={selectedStore}
              onSelectTransaction={(id) => setSelectedTxId(id)}
            />
          ) : activeTab === 'reconciliation' ? (
            <ReconciliationScreen
              selectedStore={selectedStore}
            />
          ) : activeTab === 'price-list' ? (
            <PriceListScreen
              selectedStore={selectedStore}
              onNavigateToPipeline={() => handleNavigate('pipeline')}
            />
          ) : activeTab === 'pipeline' ? (
            <ChangePipelineScreen
              selectedStore={selectedStore}
            />
          ) : activeTab === 'accounts' ? (
            <BusinessAccountsScreen />
          ) : activeTab === 'invoices' ? (
            <InvoiceCaptureScreen
              selectedStore={selectedStore}
              onNavigateToPipeline={() => handleNavigate('pipeline')}
            />
          ) : activeTab === 'ask-stores' ? (
            <AskStoresScreen
              selectedStore={selectedStore}
            />
          ) : (
            <StyleGuideScreen />
          )}
        </main>
      </div>

      {/* Global Cmd+K Command Palette */}
      <CommandPalette
        isOpen={isCommandOpen}
        onClose={() => setIsCommandOpen(false)}
        onNavigate={(tab) => handleNavigate(tab as NavTabType)}
        onSelectStore={(st) => setSelectedStore(st)}
        onSelectDate={(d) => setSelectedDate(d)}
        stores={stores}
        dates={availableDates}
        selectedStore={selectedStore}
        selectedDate={selectedDate}
      />

      {/* Transaction Detail Receipt Modal */}
      <TransactionDetailModal
        transaction={txDetail ?? null}
        onClose={() => setSelectedTxId(null)}
      />
    </div>
  );
};
