-- Financial Reporting Queries

-- Income Statement
CREATE VIEW dwh.vw_income_statement AS
SELECT 
    fd.fiscal_year,
    fd.fiscal_quarter,
    fd.fiscal_month,
    da.account_type,
    da.account_category,
    da.account_name,
    SUM(CASE WHEN da.account_type = 'Revenue' THEN fgl.credit_amount - fgl.debit_amount
             WHEN da.account_type = 'Expense' THEN fgl.debit_amount - fgl.credit_amount
             ELSE 0 END) as amount
FROM dwh.fact_general_ledger fgl
INNER JOIN dwh.dim_account da ON fgl.account_key = da.account_key
INNER JOIN dwh.dim_fiscal_date fd ON fgl.date_key = fd.date_key
WHERE da.account_type IN ('Revenue', 'Expense')
GROUP BY fd.fiscal_year, fd.fiscal_quarter, fd.fiscal_month,
         da.account_type, da.account_category, da.account_name;

-- Balance Sheet
CREATE VIEW dwh.vw_balance_sheet AS
SELECT 
    fd.fiscal_year,
    fd.fiscal_quarter,
    fd.fiscal_month,
    da.account_type,
    da.account_category,
    da.account_name,
    SUM(fgl.debit_amount - fgl.credit_amount) as balance
FROM dwh.fact_general_ledger fgl
INNER JOIN dwh.dim_account da ON fgl.account_key = da.account_key
INNER JOIN dwh.dim_fiscal_date fd ON fgl.date_key = fd.date_key
WHERE da.account_type IN ('Asset', 'Liability', 'Equity')
GROUP BY fd.fiscal_year, fd.fiscal_quarter, fd.fiscal_month,
         da.account_type, da.account_category, da.account_name;

-- Budget vs Actual
CREATE VIEW dwh.vw_budget_vs_actual AS
SELECT 
    fd.fiscal_year,
    fd.fiscal_month,
    da.account_name,
    dcc.cost_center_name,
    SUM(fb.budget_amount) as budget_amount,
    SUM(fgl.debit_amount - fgl.credit_amount) as actual_amount,
    SUM(fgl.debit_amount - fgl.credit_amount) - SUM(fb.budget_amount) as variance,
    CASE WHEN SUM(fb.budget_amount) > 0 
         THEN ((SUM(fgl.debit_amount - fgl.credit_amount) - SUM(fb.budget_amount)) / SUM(fb.budget_amount)) * 100
         ELSE 0 END as variance_pct
FROM dwh.fact_budget fb
INNER JOIN dwh.fact_general_ledger fgl 
    ON fb.account_key = fgl.account_key 
    AND fb.cost_center_key = fgl.cost_center_key
    AND fb.date_key = fgl.date_key
INNER JOIN dwh.dim_account da ON fb.account_key = da.account_key
INNER JOIN dwh.dim_cost_center dcc ON fb.cost_center_key = dcc.cost_center_key
INNER JOIN dwh.dim_fiscal_date fd ON fb.date_key = fd.date_key
GROUP BY fd.fiscal_year, fd.fiscal_month, da.account_name, dcc.cost_center_name;

-- Cash Flow Statement
CREATE VIEW dwh.vw_cash_flow AS
SELECT 
    fd.fiscal_year,
    fd.fiscal_quarter,
    CASE 
        WHEN da.account_category IN ('Operating Activities') THEN 'Operating'
        WHEN da.account_category IN ('Investing Activities') THEN 'Investing'
        WHEN da.account_category IN ('Financing Activities') THEN 'Financing'
        ELSE 'Other'
    END as cash_flow_category,
    da.account_name,
    SUM(fgl.debit_amount - fgl.credit_amount) as amount
FROM dwh.fact_general_ledger fgl
INNER JOIN dwh.dim_account da ON fgl.account_key = da.account_key
INNER JOIN dwh.dim_fiscal_date fd ON fgl.date_key = fd.date_key
WHERE da.account_type = 'Asset' AND da.account_category LIKE '%Cash%'
GROUP BY fd.fiscal_year, fd.fiscal_quarter, da.account_category, da.account_name;
