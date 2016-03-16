-- Financial Reporting Data Warehouse Schema

-- Chart of Accounts
CREATE TABLE dwh.dim_account (
    account_key BIGINT IDENTITY(1,1) PRIMARY KEY,
    account_code VARCHAR(50) NOT NULL,
    account_name VARCHAR(200),
    account_type VARCHAR(50), -- Asset, Liability, Equity, Revenue, Expense
    account_category VARCHAR(100),
    parent_account_code VARCHAR(50),
    is_active BOOLEAN,
    effective_date TIMESTAMP,
    end_date TIMESTAMP,
    is_current BOOLEAN
) DISTSTYLE ALL;

-- Cost Centers
CREATE TABLE dwh.dim_cost_center (
    cost_center_key BIGINT IDENTITY(1,1) PRIMARY KEY,
    cost_center_code VARCHAR(50) NOT NULL,
    cost_center_name VARCHAR(200),
    department VARCHAR(100),
    division VARCHAR(100),
    manager_name VARCHAR(200),
    is_active BOOLEAN
) DISTSTYLE ALL;

-- Time Dimension (Fiscal Calendar)
CREATE TABLE dwh.dim_fiscal_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL,
    fiscal_year INTEGER,
    fiscal_quarter INTEGER,
    fiscal_month INTEGER,
    fiscal_week INTEGER,
    fiscal_period VARCHAR(20),
    calendar_year INTEGER,
    calendar_quarter INTEGER,
    calendar_month INTEGER,
    is_month_end BOOLEAN,
    is_quarter_end BOOLEAN,
    is_year_end BOOLEAN
) DISTSTYLE ALL;

-- General Ledger Fact
CREATE TABLE dwh.fact_general_ledger (
    gl_key BIGINT IDENTITY(1,1),
    transaction_id VARCHAR(100),
    account_key BIGINT,
    cost_center_key BIGINT,
    date_key INTEGER,
    posting_date DATE,
    document_number VARCHAR(100),
    document_type VARCHAR(50),
    debit_amount DECIMAL(18,2),
    credit_amount DECIMAL(18,2),
    net_amount DECIMAL(18,2),
    currency_code VARCHAR(3),
    exchange_rate DECIMAL(18,6),
    amount_usd DECIMAL(18,2),
    description VARCHAR(500),
    source_system VARCHAR(50),
    created_by VARCHAR(100),
    created_date TIMESTAMP,
    load_timestamp TIMESTAMP DEFAULT GETDATE()
)
DISTKEY (date_key)
SORTKEY (date_key, account_key);

-- Budget Fact
CREATE TABLE dwh.fact_budget (
    budget_key BIGINT IDENTITY(1,1),
    account_key BIGINT,
    cost_center_key BIGINT,
    date_key INTEGER,
    budget_version VARCHAR(50),
    budget_amount DECIMAL(18,2),
    forecast_amount DECIMAL(18,2),
    currency_code VARCHAR(3),
    load_timestamp TIMESTAMP DEFAULT GETDATE()
)
DISTKEY (date_key)
SORTKEY (date_key, account_key);

-- Audit Trail
CREATE TABLE dwh.audit_trail (
    audit_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    table_name VARCHAR(100),
    record_id VARCHAR(100),
    action_type VARCHAR(20), -- INSERT, UPDATE, DELETE
    changed_by VARCHAR(100),
    changed_date TIMESTAMP,
    old_values TEXT,
    new_values TEXT
)
DISTSTYLE EVEN;

-- Reconciliation Log
CREATE TABLE dwh.reconciliation_log (
    recon_id BIGINT IDENTITY(1,1) PRIMARY KEY,
    recon_date DATE,
    source_system VARCHAR(50),
    target_system VARCHAR(50),
    account_code VARCHAR(50),
    source_balance DECIMAL(18,2),
    target_balance DECIMAL(18,2),
    difference DECIMAL(18,2),
    status VARCHAR(20), -- MATCHED, UNMATCHED, INVESTIGATING
    comments TEXT,
    reconciled_by VARCHAR(100),
    reconciled_date TIMESTAMP
)
DISTSTYLE EVEN;
