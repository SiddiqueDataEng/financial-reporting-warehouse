"""
Financial Reporting ETL
Extract, transform, and load financial data with reconciliation
"""

import psycopg2
import pandas as pd
from datetime import datetime, timedelta
import logging
from typing import Dict, List
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FinancialETL:
    """Financial data ETL with reconciliation"""
    
    def __init__(self, redshift_conn_str):
        self.conn_str = redshift_conn_str
        
    def get_connection(self):
        """Get Redshift connection"""
        return psycopg2.connect(self.conn_str)
    
    def extract_gl_data(self, start_date, end_date):
        """Extract general ledger data"""
        logger.info(f"Extracting GL data from {start_date} to {end_date}")
        
        conn = self.get_connection()
        query = """
        SELECT 
            transaction_id,
            account_code,
            cost_center_code,
            posting_date,
            document_number,
            debit_amount,
            credit_amount,
            currency_code,
            description
        FROM staging.general_ledger
        WHERE posting_date BETWEEN %s AND %s
        """
        
        df = pd.read_sql(query, conn, params=(start_date, end_date))
        conn.close()
        
        logger.info(f"Extracted {len(df)} GL transactions")
        return df
    
    def transform_gl_data(self, df):
        """Transform GL data with business rules"""
        logger.info("Transforming GL data")
        
        # Calculate net amount
        df['net_amount'] = df['debit_amount'] - df['credit_amount']
        
        # Add fiscal period
        df['fiscal_year'] = pd.to_datetime(df['posting_date']).dt.year
        df['fiscal_month'] = pd.to_datetime(df['posting_date']).dt.month
        df['fiscal_quarter'] = pd.to_datetime(df['posting_date']).dt.quarter
        
        # Currency conversion (simplified)
        df['amount_usd'] = df.apply(
            lambda row: self._convert_currency(row['net_amount'], row['currency_code']),
            axis=1
        )
        
        # Add load timestamp
        df['load_timestamp'] = datetime.now()
        
        return df
    
    def _convert_currency(self, amount, currency):
        """Convert currency to USD (simplified)"""
        # In production, use actual exchange rates
        rates = {'USD': 1.0, 'EUR': 1.1, 'GBP': 1.3, 'JPY': 0.0091}
        return amount * rates.get(currency, 1.0)
    
    def load_to_warehouse(self, df, table_name):
        """Load data to Redshift"""
        logger.info(f"Loading {len(df)} records to {table_name}")
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create temp table
        cursor.execute(f"CREATE TEMP TABLE temp_{table_name} (LIKE {table_name})")
        
        # Bulk insert using COPY (more efficient for Redshift)
        # For simplicity, using executemany here
        columns = df.columns.tolist()
        placeholders = ','.join(['%s'] * len(columns))
        
        insert_query = f"""
        INSERT INTO temp_{table_name} ({','.join(columns)})
        VALUES ({placeholders})
        """
        
        cursor.executemany(insert_query, df.values.tolist())
        
        # Merge into main table
        merge_query = f"""
        BEGIN TRANSACTION;
        
        DELETE FROM {table_name}
        WHERE transaction_id IN (SELECT transaction_id FROM temp_{table_name});
        
        INSERT INTO {table_name}
        SELECT * FROM temp_{table_name};
        
        END TRANSACTION;
        """
        
        cursor.execute(merge_query)
        conn.commit()
        conn.close()
        
        logger.info(f"Loaded successfully to {table_name}")
    
    def reconcile_balances(self, period_date):
        """Reconcile account balances"""
        logger.info(f"Reconciling balances for {period_date}")
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Calculate balances from transactions
        query = """
        INSERT INTO dwh.reconciliation_log (
            recon_date,
            account_code,
            source_balance,
            target_balance,
            difference,
            status
        )
        SELECT 
            %s as recon_date,
            account_code,
            SUM(debit_amount - credit_amount) as source_balance,
            (SELECT balance FROM staging.account_balances 
             WHERE account_code = fgl.account_code 
             AND balance_date = %s) as target_balance,
            SUM(debit_amount - credit_amount) - 
            COALESCE((SELECT balance FROM staging.account_balances 
                      WHERE account_code = fgl.account_code 
                      AND balance_date = %s), 0) as difference,
            CASE 
                WHEN ABS(SUM(debit_amount - credit_amount) - 
                    COALESCE((SELECT balance FROM staging.account_balances 
                              WHERE account_code = fgl.account_code 
                              AND balance_date = %s), 0)) < 0.01 
                THEN 'MATCHED'
                ELSE 'UNMATCHED'
            END as status
        FROM dwh.fact_general_ledger fgl
        WHERE posting_date <= %s
        GROUP BY account_code
        """
        
        cursor.execute(query, (period_date, period_date, period_date, period_date, period_date))
        conn.commit()
        
        # Get reconciliation results
        cursor.execute("""
            SELECT status, COUNT(*) 
            FROM dwh.reconciliation_log 
            WHERE recon_date = %s
            GROUP BY status
        """, (period_date,))
        
        results = cursor.fetchall()
        conn.close()
        
        recon_summary = {row[0]: row[1] for row in results}
        logger.info(f"Reconciliation summary: {recon_summary}")
        
        return recon_summary
    
    def generate_trial_balance(self, period_date):
        """Generate trial balance report"""
        logger.info(f"Generating trial balance for {period_date}")
        
        conn = self.get_connection()
        
        query = """
        SELECT 
            da.account_code,
            da.account_name,
            da.account_type,
            SUM(fgl.debit_amount) as total_debit,
            SUM(fgl.credit_amount) as total_credit,
            SUM(fgl.debit_amount - fgl.credit_amount) as balance
        FROM dwh.fact_general_ledger fgl
        INNER JOIN dwh.dim_account da ON fgl.account_key = da.account_key
        WHERE fgl.posting_date <= %s
        GROUP BY da.account_code, da.account_name, da.account_type
        ORDER BY da.account_code
        """
        
        df = pd.read_sql(query, conn, params=(period_date,))
        conn.close()
        
        return df
    
    def run_period_close(self, period_date):
        """Run period-end close process"""
        logger.info(f"Running period close for {period_date}")
        
        try:
            # 1. Extract data
            start_date = period_date.replace(day=1)
            df = self.extract_gl_data(start_date, period_date)
            
            # 2. Transform
            df_transformed = self.transform_gl_data(df)
            
            # 3. Load
            self.load_to_warehouse(df_transformed, 'dwh.fact_general_ledger')
            
            # 4. Reconcile
            recon_results = self.reconcile_balances(period_date)
            
            # 5. Generate reports
            trial_balance = self.generate_trial_balance(period_date)
            
            logger.info("Period close completed successfully")
            
            return {
                'status': 'success',
                'records_processed': len(df),
                'reconciliation': recon_results,
                'trial_balance_accounts': len(trial_balance)
            }
            
        except Exception as e:
            logger.error(f"Period close failed: {str(e)}")
            return {
                'status': 'failed',
                'error': str(e)
            }


def main():
    """Example usage"""
    
    conn_str = "host=redshift-cluster.amazonaws.com dbname=finance user=admin password=pass"
    etl = FinancialETL(conn_str)
    
    # Run period close
    period_date = datetime(2024, 1, 31)
    result = etl.run_period_close(period_date)
    
    print(f"Period close result: {result}")


if __name__ == "__main__":
    main()
