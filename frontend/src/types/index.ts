export interface Store {
  store_id: string;
  name: string;
  city?: string;
  state?: string;
  timezone: string;
}

export interface LatestStoreDate {
  store_id: string;
  business_date: string;
}

export interface HeadlineFigures {
  store_id: string;
  business_date: string;
  total_sales: string;
  counter_sales: string;
  self_checkout_sales: string;
  transaction_count: number;
  average_basket: string;
  gift_card_loads: string;
  flagged_count: number;
  last_updated: string;
}

export interface HourlySalesPoint {
  hour: string;
  sales: string;
  transaction_count: number;
}

export interface TenderBreakdownItem {
  tender_type: string;
  total_amount: string;
  transaction_count: number;
  percentage: string;
}

export interface DepartmentBreakdownItem {
  department_code: string;
  department_name: string;
  quantity: string;
  sales: string;
  percentage: string;
}

export interface WatchListItem {
  id: number;
  sequence_no: number;
  business_date: string;
  type: string;
  status: string;
  device_id: string;
  staff_id: string;
  timestamp: string;
  amount: string;
  watch_reasons: string[];
  is_flagged: boolean;
  flag_reason?: string;
}

export interface WatchListResponse {
  items: WatchListItem[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface TransactionSummaryItem {
  id: number;
  store_id: string;
  sequence_no: number;
  business_date: string;
  type: string;
  status: string;
  device_id: string;
  staff_id: string;
  started_at: string;
  net_sales: string;
  grand_total: string;
  is_flagged_for_review: boolean;
  flag_reason?: string;
}

export interface TransactionSearchResponse {
  items: TransactionSummaryItem[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface TransactionLineDetail {
  line_no: number;
  line_type: string;
  item_code?: string;
  variant_code?: string;
  description?: string;
  department_code?: string;
  quantity: string;
  unit_price: string;
  extended_amount: string;
  tax_group?: string;
  is_voided: boolean;
  is_flagged: boolean;
  flag_reason?: string;
}

export interface TransactionTenderDetail {
  tender_type: string;
  amount: string;
  tendered?: string;
  change?: string;
  card_type?: string;
  card_last4?: string;
  wallet_type?: string;
  account_id?: string;
}

export interface TransactionTaxDetail {
  tax_group: string;
  taxable_amount: string;
  tax_amount: string;
}

export interface TransactionDetailResponse {
  id: number;
  store_id: string;
  sequence_no: number;
  business_date: string;
  batch_seq: number;
  type: string;
  status: string;
  device_id: string;
  device_type?: string;
  staff_id: string;
  staff_name?: string;
  shift_no: number;
  started_at: string;
  ended_at: string;
  original_sequence_no?: number;
  net_sales: string;
  tax_total: string;
  gift_card_loads: string;
  grand_total: string;
  is_flagged_for_review: boolean;
  flag_reason?: string;
  lines: TransactionLineDetail[];
  tenders: TransactionTenderDetail[];
  taxes: TransactionTaxDetail[];
}

// --- Phase 5: Price List & Pipeline Types ---

export interface ItemListItem {
  item_code: string;
  variant_code: string;
  description?: string;
  department_code?: string;
  department_name?: string;
  price: string;
  pending_price?: string;
  pending_change_id?: string;
  tax_group?: string;
  min_age?: number;
  unit?: string;
  containers?: number;
  active: boolean;
  is_known_master: boolean;
}

export interface PriceListResponse {
  items: ItemListItem[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface BulkPriceRulePreviewRequest {
  store_id: string;
  department_code?: string;
  rule_type: 'PERCENTAGE' | 'FIXED';
  delta: number;
  rounding_rule: 'NONE' | 'NEAREST_99' | 'NEAREST_49' | 'NEAREST_95' | 'ROUND_CENTS';
}

export interface BulkPriceChangePreviewItem {
  item_code: string;
  variant_code: string;
  description: string;
  department_code: string;
  old_price: string;
  new_price: string;
  delta: string;
}

export interface BulkPriceRulePreviewResponse {
  items: BulkPriceChangePreviewItem[];
  total_affected: number;
}

export interface PriceChangeItemInput {
  action: 'update' | 'add' | 'deactivate';
  code: string;
  variant: string;
  description?: string;
  dept?: string;
  price?: number | string;
  tax_group?: string;
  min_age?: number;
  unit?: string;
  containers?: number;
}

export interface SubmitPriceChangeRequest {
  store_id: string;
  items: PriceChangeItemInput[];
  change_id?: string;
}

export interface PriceChangeRecord {
  id: number;
  change_id: string;
  store_id: string;
  status: 'PENDING' | 'APPLIED' | 'PARTIAL' | 'REJECTED';
  sent_file_path?: string;
  raw_xml?: string;
  payload?: any[];
  error_code?: string;
  rejection_reason?: string;
  parent_change_id?: string;
  created_at: string;
  resolved_at?: string;
}

export interface PriceChangesListResponse {
  items: PriceChangeRecord[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

// --- Business Accounts Types ---

export interface BusinessAccountItem {
  account_id: string;
  business_name: string;
  home_store?: string;
  credit_limit: string;
  terms: string;
  status: string;
  current_balance: string;
  available_credit: string;
}

export interface BusinessAccountChargeItem {
  transaction_id: number;
  business_date: string;
  sequence_no: number;
  device_id: string;
  store_id: string;
  amount: string;
}

export interface BusinessAccountStatementResponse {
  account_id: string;
  business_name: string;
  home_store?: string;
  credit_limit: string;
  terms: string;
  status: string;
  year: number;
  month: number;
  opening_balance: string;
  total_charges: string;
  total_payments: string;
  closing_balance: string;
  available_credit: string;
  charges: BusinessAccountChargeItem[];
}

// --- Phase 6: AI Features Types ---

export interface SampleInvoiceFile {
  file_name: string;
  file_path: string;
  file_size: number;
  is_pdf: boolean;
}

export interface CandidateMatch {
  item_code: string;
  variant_code: string;
  description: string;
  department_code: string;
  price: string;
  confidence_score: string;
}

export interface ValidatedInvoiceLine {
  line_number: number;
  raw_item_code?: string;
  description: string;
  quantity_cases: string;
  units_per_case: number;
  case_cost: string;
  extracted_unit_cost?: string;
  computed_unit_cost: string;
  extracted_line_total?: string;
  computed_line_total: string;
  line_total_mismatch: boolean;
  unit_cost_mismatch: boolean;
  matched_item_code?: string;
  matched_variant_code?: string;
  matched_description?: string;
  current_retail_price?: string;
  current_margin_pct?: string;
  match_confidence: string;
  match_type: string;
  candidate_matches: CandidateMatch[];
  validation_flags: string[];
}

export interface ValidatedInvoice {
  supplier_name: string;
  invoice_number: string;
  invoice_date: string;
  due_date?: string;
  terms?: string;
  po_number?: string;
  store_id?: string;
  extracted_subtotal?: string;
  computed_subtotal: string;
  fees: string;
  discounts: string;
  extracted_total?: string;
  computed_total: string;
  subtotal_mismatch: boolean;
  total_mismatch: boolean;
  validation_flags: string[];
  lines: ValidatedInvoiceLine[];
}

export interface PricingSuggestion {
  item_code: string;
  variant_code: string;
  description: string;
  department_code?: string;
  unit_cost: string;
  current_price: string;
  current_margin_pct: string;
  target_margin_pct: string;
  suggested_price: string;
  suggested_margin_pct: string;
  price_change_amount: string;
}

export interface AskStoresResponse {
  question: string;
  answer: string;
  tool_called?: string;
  parameters?: Record<string, any>;
  result_table?: Record<string, any>[];
  columns?: string[];
  is_unanswerable: boolean;
}


