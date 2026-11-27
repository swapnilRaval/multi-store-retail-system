# Brightleaf Platform — Entity Relationship Diagram

```mermaid
erDiagram
    stores ||--o{ purchases : references
    stores ||--o{ business_accounts : references
    stores ||--o{ devices : references
    purchases ||--o{ purchase_lines : references
    departments ||--o{ items : references
    stores ||--o{ reconciliation_log : references
    processed_files ||--o{ import_log : references
    transactions ||--o{ tenders : references
    stores ||--o{ staff : references
    processed_files ||--o{ transactions : references
    stores ||--o{ transactions : references
    transactions ||--o{ cash_drops : references
    processed_files ||--o{ shift_summaries : references
    stores ||--o{ shift_summaries : references
    processed_files ||--o{ eod_summaries : references
    stores ||--o{ eod_summaries : references
    stores ||--o{ price_changes : references
    transactions ||--o{ transaction_lines : references
    transactions ||--o{ transaction_taxes : references
    quarantined_files {
        INTEGER id PK
        TEXT file_path
        TEXT file_name
        VARCHAR content_hash
        VARCHAR error_stage
        TEXT reason
        TEXT raw_snippet
        TIMESTAMP quarantined_at
    }
    purchases {
        BIGINT id PK
        VARCHAR supplier_name
        VARCHAR invoice_number
        DATE invoice_date
        DATE due_date
        VARCHAR terms
        VARCHAR po_number
        NUMERIC subtotal
        NUMERIC fees
        NUMERIC discounts
        NUMERIC total_amount
        VARCHAR store_id FK
        VARCHAR file_path
        JSON raw_extraction
        JSON validation_flags
        TIMESTAMP created_at
    }
    stores {
        VARCHAR store_id PK
        VARCHAR name
        TEXT address
        VARCHAR city
        VARCHAR state
        VARCHAR timezone
        TIMESTAMP created_at
    }
    business_accounts {
        VARCHAR account_id PK
        VARCHAR business_name
        VARCHAR home_store FK
        NUMERIC credit_limit
        VARCHAR terms
        VARCHAR status
        BOOLEAN is_known_master
    }
    devices {
        VARCHAR store_id PK,FK
        VARCHAR device_id PK
        VARCHAR device_type
        VARCHAR display_name
        BOOLEAN is_known_master
    }
    purchase_lines {
        BIGINT id PK
        BIGINT purchase_id FK
        VARCHAR raw_item_code
        VARCHAR description
        NUMERIC quantity_cases
        INTEGER units_per_case
        NUMERIC case_cost
        NUMERIC unit_cost
        NUMERIC line_total
        VARCHAR matched_item_code
        VARCHAR matched_variant_code
        NUMERIC match_confidence
        VARCHAR match_type
        TEXT validation_notes
    }
    departments {
        VARCHAR code PK
        VARCHAR name
        VARCHAR default_tax_group
        INTEGER min_age
        BOOLEAN is_known_master
    }
    items {
        VARCHAR item_code PK
        VARCHAR variant_code PK
        VARCHAR description
        VARCHAR department_code FK
        NUMERIC price
        VARCHAR tax_group
        INTEGER min_age
        VARCHAR unit
        INTEGER containers
        BOOLEAN active
        BOOLEAN is_known_master
    }
    reconciliation_log {
        BIGINT id PK
        VARCHAR store_id FK
        DATE business_date
        VARCHAR reconciliation_type
        VARCHAR target_identifier
        NUMERIC hub_reported_value
        NUMERIC computed_value
        NUMERIC discrepancy_amount
        VARCHAR status
        TEXT anomaly_notes
        TIMESTAMP created_at
    }
    import_log {
        INTEGER id PK
        INTEGER file_id FK
        TEXT file_name
        VARCHAR format_version
        INTEGER records_accepted
        INTEGER records_duplicate
        INTEGER records_flagged
        INTEGER processing_duration_ms
        VARCHAR status
        TEXT error_summary
        TIMESTAMP created_at
    }
    tenders {
        BIGINT id PK
        BIGINT transaction_id FK
        VARCHAR tender_type
        NUMERIC amount
        NUMERIC tendered
        NUMERIC change
        VARCHAR card_type
        VARCHAR card_last4
        VARCHAR auth_code
        VARCHAR wallet_type
        VARCHAR account_id
        BOOLEAN is_flagged_for_review
        TEXT flag_reason
    }
    staff {
        VARCHAR store_id PK,FK
        VARCHAR staff_id PK
        VARCHAR name
        VARCHAR role
        BOOLEAN is_known_master
    }
    transactions {
        BIGINT id PK
        VARCHAR store_id FK
        INTEGER sequence_no
        DATE business_date
        INTEGER batch_seq
        INTEGER source_file_id FK
        VARCHAR type
        VARCHAR status
        VARCHAR device_id
        VARCHAR staff_id
        INTEGER shift_no
        TIMESTAMP started_at
        TIMESTAMP ended_at
        INTEGER original_sequence_no
        NUMERIC net_sales
        NUMERIC tax_total
        NUMERIC gift_card_loads
        NUMERIC grand_total
        BOOLEAN is_flagged_for_review
        TEXT flag_reason
        TIMESTAMP created_at
    }
    cash_drops {
        BIGINT id PK
        BIGINT transaction_id FK
        VARCHAR envelope_no
        NUMERIC amount
        VARCHAR status
    }
    shift_summaries {
        BIGINT id PK
        INTEGER source_file_id FK
        VARCHAR store_id FK
        DATE business_date
        INTEGER shift_no
        TIMESTAMP closed_at
        NUMERIC opening_float
        NUMERIC counted_cash
        NUMERIC expected_cash
        NUMERIC cash_variance
        JSON raw_summary
        TIMESTAMP created_at
    }
    eod_summaries {
        BIGINT id PK
        INTEGER source_file_id FK
        VARCHAR store_id FK
        DATE business_date
        TIMESTAMP closed_at
        INTEGER transaction_count
        NUMERIC net_sales
        NUMERIC tax_total
        NUMERIC gift_card_loads
        NUMERIC grand_total
        JSON raw_summary
        TIMESTAMP created_at
    }
    price_changes {
        BIGINT id PK
        VARCHAR change_id
        VARCHAR store_id FK
        VARCHAR status
        TEXT sent_file_path
        TEXT raw_xml
        JSON payload
        VARCHAR error_code
        TEXT rejection_reason
        VARCHAR parent_change_id
        TIMESTAMP created_at
        TIMESTAMP resolved_at
    }
    processed_files {
        INTEGER id PK
        TEXT file_path
        TEXT file_name
        VARCHAR content_hash
        VARCHAR file_format
        VARCHAR file_type
        VARCHAR store_id
        DATE business_date
        INTEGER batch_seq
        INTEGER record_count
        BIGINT file_size_bytes
        TIMESTAMP file_created_at
        TIMESTAMP processed_at
    }
    transaction_lines {
        BIGINT id PK
        BIGINT transaction_id FK
        INTEGER line_no
        VARCHAR line_type
        VARCHAR item_code
        VARCHAR variant_code
        VARCHAR description
        VARCHAR department_code
        NUMERIC quantity
        NUMERIC unit_price
        NUMERIC extended_amount
        VARCHAR tax_group
        BOOLEAN is_voided
        VARCHAR gift_card_action
        VARCHAR card_suffix
        BOOLEAN is_flagged_for_review
        TEXT flag_reason
    }
    transaction_taxes {
        BIGINT id PK
        BIGINT transaction_id FK
        VARCHAR tax_group
        NUMERIC taxable_amount
        NUMERIC tax_amount
    }
```

## Database Tables & Schema Overview

### `business_accounts`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `account_id` | `VARCHAR(20)` | **PK**, NOT NULL | - |
| `business_name` | `VARCHAR(100)` | NOT NULL | - |
| `home_store` | `VARCHAR(10)` | **FK** -> `stores.store_id` | - |
| `credit_limit` | `NUMERIC(12, 2)` | NOT NULL | - |
| `terms` | `VARCHAR(20)` | NOT NULL | - |
| `status` | `VARCHAR(20)` | NOT NULL | - |
| `is_known_master` | `BOOLEAN` | NOT NULL | - |

### `cash_drops`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `transaction_id` | `BIGINT` | **FK** -> `transactions.id`, NOT NULL | - |
| `envelope_no` | `VARCHAR(20)` | - | - |
| `amount` | `NUMERIC(12, 2)` | NOT NULL | - |
| `status` | `VARCHAR(20)` | NOT NULL | - |

### `departments`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `code` | `VARCHAR(10)` | **PK**, NOT NULL | - |
| `name` | `VARCHAR(50)` | NOT NULL | - |
| `default_tax_group` | `VARCHAR(10)` | - | - |
| `min_age` | `INTEGER` | NOT NULL | - |
| `is_known_master` | `BOOLEAN` | NOT NULL | - |

### `devices`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `store_id` | `VARCHAR(10)` | **PK**, **FK** -> `stores.store_id`, NOT NULL | - |
| `device_id` | `VARCHAR(10)` | **PK**, NOT NULL | - |
| `device_type` | `VARCHAR(20)` | NOT NULL | - |
| `display_name` | `VARCHAR(50)` | - | - |
| `is_known_master` | `BOOLEAN` | NOT NULL | - |

### `eod_summaries`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `source_file_id` | `INTEGER` | **FK** -> `processed_files.id` | - |
| `store_id` | `VARCHAR(10)` | **FK** -> `stores.store_id`, NOT NULL | - |
| `business_date` | `DATE` | NOT NULL | - |
| `closed_at` | `TIMESTAMP` | NOT NULL | - |
| `transaction_count` | `INTEGER` | NOT NULL | - |
| `net_sales` | `NUMERIC(12, 2)` | NOT NULL | - |
| `tax_total` | `NUMERIC(12, 2)` | NOT NULL | - |
| `gift_card_loads` | `NUMERIC(12, 2)` | NOT NULL | - |
| `grand_total` | `NUMERIC(12, 2)` | NOT NULL | - |
| `raw_summary` | `JSON` | NOT NULL | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

### `import_log`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | **PK**, NOT NULL | - |
| `file_id` | `INTEGER` | **FK** -> `processed_files.id` | - |
| `file_name` | `TEXT` | NOT NULL | - |
| `format_version` | `VARCHAR(10)` | NOT NULL | - |
| `records_accepted` | `INTEGER` | NOT NULL | - |
| `records_duplicate` | `INTEGER` | NOT NULL | - |
| `records_flagged` | `INTEGER` | NOT NULL | - |
| `processing_duration_ms` | `INTEGER` | - | - |
| `status` | `VARCHAR(20)` | NOT NULL | - |
| `error_summary` | `TEXT` | - | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

### `items`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `item_code` | `VARCHAR(30)` | **PK**, NOT NULL | - |
| `variant_code` | `VARCHAR(10)` | **PK**, NOT NULL | - |
| `description` | `VARCHAR(100)` | NOT NULL | - |
| `department_code` | `VARCHAR(10)` | **FK** -> `departments.code` | - |
| `price` | `NUMERIC(12, 2)` | NOT NULL | - |
| `tax_group` | `VARCHAR(10)` | NOT NULL | - |
| `min_age` | `INTEGER` | NOT NULL | - |
| `unit` | `VARCHAR(10)` | NOT NULL | - |
| `containers` | `INTEGER` | NOT NULL | - |
| `active` | `BOOLEAN` | NOT NULL | - |
| `is_known_master` | `BOOLEAN` | NOT NULL | - |

### `price_changes`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `change_id` | `VARCHAR(50)` | NOT NULL | - |
| `store_id` | `VARCHAR(10)` | **FK** -> `stores.store_id`, NOT NULL | - |
| `status` | `VARCHAR(20)` | NOT NULL | - |
| `sent_file_path` | `TEXT` | - | - |
| `raw_xml` | `TEXT` | - | - |
| `payload` | `JSON` | NOT NULL | - |
| `error_code` | `VARCHAR(20)` | - | - |
| `rejection_reason` | `TEXT` | - | - |
| `parent_change_id` | `VARCHAR(50)` | - | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |
| `resolved_at` | `TIMESTAMP` | - | - |

### `processed_files`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | **PK**, NOT NULL | - |
| `file_path` | `TEXT` | NOT NULL | - |
| `file_name` | `TEXT` | NOT NULL | - |
| `content_hash` | `VARCHAR(64)` | NOT NULL | - |
| `file_format` | `VARCHAR(10)` | NOT NULL | - |
| `file_type` | `VARCHAR(20)` | NOT NULL | - |
| `store_id` | `VARCHAR(10)` | NOT NULL | - |
| `business_date` | `DATE` | - | - |
| `batch_seq` | `INTEGER` | - | - |
| `record_count` | `INTEGER` | - | - |
| `file_size_bytes` | `BIGINT` | NOT NULL | - |
| `file_created_at` | `TIMESTAMP` | - | - |
| `processed_at` | `TIMESTAMP` | NOT NULL | - |

### `purchase_lines`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `purchase_id` | `BIGINT` | **FK** -> `purchases.id`, NOT NULL | - |
| `raw_item_code` | `VARCHAR(50)` | - | - |
| `description` | `VARCHAR(255)` | NOT NULL | - |
| `quantity_cases` | `NUMERIC(10, 2)` | NOT NULL | - |
| `units_per_case` | `INTEGER` | NOT NULL | - |
| `case_cost` | `NUMERIC(12, 2)` | NOT NULL | - |
| `unit_cost` | `NUMERIC(12, 4)` | NOT NULL | - |
| `line_total` | `NUMERIC(12, 2)` | NOT NULL | - |
| `matched_item_code` | `VARCHAR(50)` | - | - |
| `matched_variant_code` | `VARCHAR(10)` | - | - |
| `match_confidence` | `NUMERIC(5, 2)` | - | - |
| `match_type` | `VARCHAR(20)` | - | - |
| `validation_notes` | `TEXT` | - | - |

### `purchases`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `supplier_name` | `VARCHAR(100)` | NOT NULL | - |
| `invoice_number` | `VARCHAR(50)` | NOT NULL | - |
| `invoice_date` | `DATE` | NOT NULL | - |
| `due_date` | `DATE` | - | - |
| `terms` | `VARCHAR(50)` | - | - |
| `po_number` | `VARCHAR(50)` | - | - |
| `subtotal` | `NUMERIC(12, 2)` | NOT NULL | - |
| `fees` | `NUMERIC(12, 2)` | NOT NULL | - |
| `discounts` | `NUMERIC(12, 2)` | NOT NULL | - |
| `total_amount` | `NUMERIC(12, 2)` | NOT NULL | - |
| `store_id` | `VARCHAR(10)` | **FK** -> `stores.store_id` | - |
| `file_path` | `VARCHAR(255)` | - | - |
| `raw_extraction` | `JSON` | - | - |
| `validation_flags` | `JSON` | - | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

### `quarantined_files`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | **PK**, NOT NULL | - |
| `file_path` | `TEXT` | NOT NULL | - |
| `file_name` | `TEXT` | NOT NULL | - |
| `content_hash` | `VARCHAR(64)` | - | - |
| `error_stage` | `VARCHAR(50)` | NOT NULL | - |
| `reason` | `TEXT` | NOT NULL | - |
| `raw_snippet` | `TEXT` | - | - |
| `quarantined_at` | `TIMESTAMP` | NOT NULL | - |

### `reconciliation_log`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `store_id` | `VARCHAR(10)` | **FK** -> `stores.store_id`, NOT NULL | - |
| `business_date` | `DATE` | NOT NULL | - |
| `reconciliation_type` | `VARCHAR(20)` | NOT NULL | - |
| `target_identifier` | `VARCHAR(50)` | - | - |
| `hub_reported_value` | `NUMERIC(12, 2)` | NOT NULL | - |
| `computed_value` | `NUMERIC(12, 2)` | NOT NULL | - |
| `discrepancy_amount` | `NUMERIC(12, 2)` | NOT NULL | - |
| `status` | `VARCHAR(20)` | NOT NULL | - |
| `anomaly_notes` | `TEXT` | - | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

### `shift_summaries`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `source_file_id` | `INTEGER` | **FK** -> `processed_files.id` | - |
| `store_id` | `VARCHAR(10)` | **FK** -> `stores.store_id`, NOT NULL | - |
| `business_date` | `DATE` | NOT NULL | - |
| `shift_no` | `INTEGER` | NOT NULL | - |
| `closed_at` | `TIMESTAMP` | NOT NULL | - |
| `opening_float` | `NUMERIC(12, 2)` | NOT NULL | - |
| `counted_cash` | `NUMERIC(12, 2)` | NOT NULL | - |
| `expected_cash` | `NUMERIC(12, 2)` | - | - |
| `cash_variance` | `NUMERIC(12, 2)` | - | - |
| `raw_summary` | `JSON` | NOT NULL | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

### `staff`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `store_id` | `VARCHAR(10)` | **PK**, **FK** -> `stores.store_id`, NOT NULL | - |
| `staff_id` | `VARCHAR(10)` | **PK**, NOT NULL | - |
| `name` | `VARCHAR(100)` | NOT NULL | - |
| `role` | `VARCHAR(50)` | - | - |
| `is_known_master` | `BOOLEAN` | NOT NULL | - |

### `stores`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `store_id` | `VARCHAR(10)` | **PK**, NOT NULL | - |
| `name` | `VARCHAR(100)` | NOT NULL | - |
| `address` | `TEXT` | - | - |
| `city` | `VARCHAR(50)` | - | - |
| `state` | `VARCHAR(10)` | - | - |
| `timezone` | `VARCHAR(50)` | NOT NULL | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

### `tenders`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `transaction_id` | `BIGINT` | **FK** -> `transactions.id`, NOT NULL | - |
| `tender_type` | `VARCHAR(20)` | NOT NULL | - |
| `amount` | `NUMERIC(12, 2)` | NOT NULL | - |
| `tendered` | `NUMERIC(12, 2)` | - | - |
| `change` | `NUMERIC(12, 2)` | - | - |
| `card_type` | `VARCHAR(20)` | - | - |
| `card_last4` | `VARCHAR(10)` | - | - |
| `auth_code` | `VARCHAR(30)` | - | - |
| `wallet_type` | `VARCHAR(30)` | - | - |
| `account_id` | `VARCHAR(20)` | - | - |
| `is_flagged_for_review` | `BOOLEAN` | NOT NULL | - |
| `flag_reason` | `TEXT` | - | - |

### `transaction_lines`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `transaction_id` | `BIGINT` | **FK** -> `transactions.id`, NOT NULL | - |
| `line_no` | `INTEGER` | NOT NULL | - |
| `line_type` | `VARCHAR(20)` | NOT NULL | - |
| `item_code` | `VARCHAR(30)` | - | - |
| `variant_code` | `VARCHAR(10)` | - | - |
| `description` | `VARCHAR(100)` | - | - |
| `department_code` | `VARCHAR(10)` | - | - |
| `quantity` | `NUMERIC(10, 3)` | NOT NULL | - |
| `unit_price` | `NUMERIC(12, 2)` | NOT NULL | - |
| `extended_amount` | `NUMERIC(12, 2)` | NOT NULL | - |
| `tax_group` | `VARCHAR(10)` | - | - |
| `is_voided` | `BOOLEAN` | NOT NULL | - |
| `gift_card_action` | `VARCHAR(20)` | - | - |
| `card_suffix` | `VARCHAR(10)` | - | - |
| `is_flagged_for_review` | `BOOLEAN` | NOT NULL | - |
| `flag_reason` | `TEXT` | - | - |

### `transaction_taxes`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `transaction_id` | `BIGINT` | **FK** -> `transactions.id`, NOT NULL | - |
| `tax_group` | `VARCHAR(10)` | NOT NULL | - |
| `taxable_amount` | `NUMERIC(12, 2)` | NOT NULL | - |
| `tax_amount` | `NUMERIC(12, 2)` | NOT NULL | - |

### `transactions`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `BIGINT` | **PK**, NOT NULL | - |
| `store_id` | `VARCHAR(10)` | **FK** -> `stores.store_id`, NOT NULL | - |
| `sequence_no` | `INTEGER` | NOT NULL | - |
| `business_date` | `DATE` | NOT NULL | - |
| `batch_seq` | `INTEGER` | NOT NULL | - |
| `source_file_id` | `INTEGER` | **FK** -> `processed_files.id` | - |
| `type` | `VARCHAR(20)` | NOT NULL | - |
| `status` | `VARCHAR(20)` | NOT NULL | - |
| `device_id` | `VARCHAR(10)` | NOT NULL | - |
| `staff_id` | `VARCHAR(10)` | NOT NULL | - |
| `shift_no` | `INTEGER` | NOT NULL | - |
| `started_at` | `TIMESTAMP` | NOT NULL | - |
| `ended_at` | `TIMESTAMP` | NOT NULL | - |
| `original_sequence_no` | `INTEGER` | - | - |
| `net_sales` | `NUMERIC(12, 2)` | NOT NULL | - |
| `tax_total` | `NUMERIC(12, 2)` | NOT NULL | - |
| `gift_card_loads` | `NUMERIC(12, 2)` | NOT NULL | - |
| `grand_total` | `NUMERIC(12, 2)` | NOT NULL | - |
| `is_flagged_for_review` | `BOOLEAN` | NOT NULL | - |
| `flag_reason` | `TEXT` | - | - |
| `created_at` | `TIMESTAMP` | NOT NULL | - |

