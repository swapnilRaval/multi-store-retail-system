import {
  Store,
  LatestStoreDate,
  HeadlineFigures,
  HourlySalesPoint,
  TenderBreakdownItem,
  DepartmentBreakdownItem,
  WatchListResponse,
  TransactionSearchResponse,
  TransactionDetailResponse,
} from '../types';

const BASE_URL = '/api';

export async function fetchStores(): Promise<Store[]> {
  const res = await fetch(`${BASE_URL}/stores`);
  if (!res.ok) throw new Error(`Failed to fetch stores: ${res.statusText}`);
  return res.json();
}

export async function fetchStoreDates(storeId: string): Promise<string[]> {
  const res = await fetch(`${BASE_URL}/stores/${storeId}/dates`);
  if (!res.ok) throw new Error(`Failed to fetch dates for store ${storeId}`);
  return res.json();
}

export async function fetchLatestStoreDate(): Promise<LatestStoreDate> {
  const res = await fetch(`${BASE_URL}/dashboard/latest`);
  if (!res.ok) throw new Error(`Failed to fetch latest store & date`);
  return res.json();
}

export async function fetchHeadlineFigures(storeId: string, businessDate: string): Promise<HeadlineFigures> {
  const res = await fetch(`${BASE_URL}/dashboard/headline?store_id=${storeId}&business_date=${businessDate}`);
  if (!res.ok) throw new Error(`Failed to fetch headline figures`);
  return res.json();
}

export async function fetchSalesByHour(storeId: string, businessDate: string): Promise<HourlySalesPoint[]> {
  const res = await fetch(`${BASE_URL}/dashboard/sales-by-hour?store_id=${storeId}&business_date=${businessDate}`);
  if (!res.ok) throw new Error(`Failed to fetch hourly sales`);
  return res.json();
}

export async function fetchTendersBreakdown(storeId: string, businessDate: string): Promise<TenderBreakdownItem[]> {
  const res = await fetch(`${BASE_URL}/dashboard/tenders?store_id=${storeId}&business_date=${businessDate}`);
  if (!res.ok) throw new Error(`Failed to fetch tenders breakdown`);
  return res.json();
}

export async function fetchDepartmentsBreakdown(storeId: string, businessDate: string): Promise<DepartmentBreakdownItem[]> {
  const res = await fetch(`${BASE_URL}/dashboard/departments?store_id=${storeId}&business_date=${businessDate}`);
  if (!res.ok) throw new Error(`Failed to fetch departments breakdown`);
  return res.json();
}

export async function fetchWatchList(storeId: string, businessDate: string, page: number = 1, limit: number = 20): Promise<WatchListResponse> {
  const res = await fetch(`${BASE_URL}/dashboard/watch-list?store_id=${storeId}&business_date=${businessDate}&page=${page}&limit=${limit}`);
  if (!res.ok) throw new Error(`Failed to fetch watch list`);
  return res.json();
}

export async function searchTransactions(params: Record<string, any>): Promise<TransactionSearchResponse> {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      query.append(key, String(val));
    }
  });
  const res = await fetch(`${BASE_URL}/transactions?${query.toString()}`);
  if (!res.ok) throw new Error(`Failed to search transactions`);
  return res.json();
}

export async function fetchTransactionDetail(id: number): Promise<TransactionDetailResponse> {
  const res = await fetch(`${BASE_URL}/transactions/${id}`);
  if (!res.ok) throw new Error(`Failed to fetch transaction detail`);
  return res.json();
}

// --- Phase 5 API Calls ---

export async function fetchPriceList(params: {
  store_id?: string;
  department_code?: string;
  search?: string;
  active_only?: boolean;
  page?: number;
  limit?: number;
}): Promise<import('../types').PriceListResponse> {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      query.append(key, String(val));
    }
  });
  const res = await fetch(`${BASE_URL}/price-list?${query.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch price list`);
  return res.json();
}

export async function previewBulkPriceRule(
  req: import('../types').BulkPriceRulePreviewRequest
): Promise<import('../types').BulkPriceRulePreviewResponse> {
  const res = await fetch(`${BASE_URL}/price-changes/preview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to preview bulk price change');
  }
  return res.json();
}

export async function submitPriceChange(
  req: import('../types').SubmitPriceChangeRequest
): Promise<import('../types').PriceChangeRecord> {
  const res = await fetch(`${BASE_URL}/price-changes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to submit price change');
  }
  return res.json();
}

export async function fetchPriceChanges(params: {
  store_id?: string;
  page?: number;
  limit?: number;
}): Promise<import('../types').PriceChangesListResponse> {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== '') {
      query.append(key, String(val));
    }
  });
  const res = await fetch(`${BASE_URL}/price-changes?${query.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch price changes history`);
  return res.json();
}

export async function fixAndResendPriceChange(
  changeId: string,
  items: import('../types').PriceChangeItemInput[]
): Promise<import('../types').PriceChangeRecord> {
  const res = await fetch(`${BASE_URL}/price-changes/${changeId}/resend`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ items }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to resend price change');
  }
  return res.json();
}

export async function fetchBusinessAccounts(): Promise<import('../types').BusinessAccountItem[]> {
  const res = await fetch(`${BASE_URL}/business-accounts`);
  if (!res.ok) throw new Error(`Failed to fetch business accounts`);
  return res.json();
}

export async function fetchBusinessAccountStatement(
  accountId: string,
  year: number = 2026,
  month: number = 10
): Promise<import('../types').BusinessAccountStatementResponse> {
  const res = await fetch(`${BASE_URL}/business-accounts/${accountId}/statement?year=${year}&month=${month}`);
  if (!res.ok) throw new Error(`Failed to fetch account statement for ${accountId}`);
  return res.json();
}

// --- Phase 6: AI Features Client Methods ---

export async function fetchSampleInvoices(): Promise<import('../types').SampleInvoiceFile[]> {
  const res = await fetch(`${BASE_URL}/invoices/samples`);
  if (!res.ok) throw new Error('Failed to fetch sample invoices');
  return res.json();
}

export async function extractInvoice(
  filePath: string,
  storeId?: string
): Promise<import('../types').ValidatedInvoice> {
  const res = await fetch(`${BASE_URL}/invoices/extract`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ file_path: filePath, store_id: storeId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to extract invoice');
  }
  return res.json();
}

export async function fetchPricingSuggestions(
  validatedInvoice: import('../types').ValidatedInvoice,
  targetMarginPct: number = 35.0
): Promise<import('../types').PricingSuggestion[]> {
  const res = await fetch(`${BASE_URL}/invoices/suggest-prices`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      validated_invoice: validatedInvoice,
      target_margin_pct: targetMarginPct,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to compute margin suggestions');
  }
  return res.json();
}

export async function confirmInvoice(payload: any): Promise<any> {
  const res = await fetch(`${BASE_URL}/invoices/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to confirm purchase');
  }
  return res.json();
}

export async function askStoresQuery(
  question: string,
  storeId?: string
): Promise<import('../types').AskStoresResponse> {
  const res = await fetch(`${BASE_URL}/ask-stores`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, store_id: storeId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to answer query');
  }
  return res.json();
}

export async function fetchAskStoresTools(): Promise<any[]> {
  const res = await fetch(`${BASE_URL}/ask-stores/tools`);
  if (!res.ok) throw new Error('Failed to fetch store tools');
  return res.json();
}


