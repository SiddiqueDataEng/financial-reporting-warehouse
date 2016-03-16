"""
Financial Reporting API
REST API for financial reports and reconciliation
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
import pandas as pd
from datetime import datetime
import logging

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection
REDSHIFT_CONN = "host=redshift-cluster.amazonaws.com dbname=finance user=admin password=pass"


def get_db_connection():
    return psycopg2.connect(REDSHIFT_CONN)


@app.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'healthy'})


@app.route('/api/reports/income-statement', methods=['GET'])
def income_statement():
    """Get income statement"""
    try:
        fiscal_year = request.args.get('fiscal_year', type=int)
        fiscal_quarter = request.args.get('fiscal_quarter', type=int)
        
        conn = get_db_connection()
        
        query = """
        SELECT * FROM dwh.vw_income_statement
        WHERE fiscal_year = %s
        """
        params = [fiscal_year]
        
        if fiscal_quarter:
            query += " AND fiscal_quarter = %s"
            params.append(fiscal_quarter)
        
        df = pd.read_sql(query, conn, params=params)
        conn.close()
        
        return jsonify(df.to_dict('records'))
        
    except Exception as e:
        logger.error(f"Error generating income statement: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/reports/balance-sheet', methods=['GET'])
def balance_sheet():
    """Get balance sheet"""
    try:
        period_date = request.args.get('period_date')
        
        conn = get_db_connection()
        
        query = """
        SELECT * FROM dwh.vw_balance_sheet
        WHERE fiscal_year = EXTRACT(YEAR FROM %s::DATE)
        AND fiscal_month = EXTRACT(MONTH FROM %s::DATE)
        """
        
        df = pd.read_sql(query, conn, params=(period_date, period_date))
        conn.close()
        
        return jsonify(df.to_dict('records'))
        
    except Exception as e:
        logger.error(f"Error generating balance sheet: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/reconciliation/status', methods=['GET'])
def reconciliation_status():
    """Get reconciliation status"""
    try:
        recon_date = request.args.get('recon_date')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
        SELECT 
            status,
            COUNT(*) as count,
            SUM(ABS(difference)) as total_difference
        FROM dwh.reconciliation_log
        WHERE recon_date = %s
        GROUP BY status
        """
        
        cursor.execute(query, (recon_date,))
        results = cursor.fetchall()
        
        status_summary = [
            {
                'status': row[0],
                'count': row[1],
                'total_difference': float(row[2]) if row[2] else 0
            }
            for row in results
        ]
        
        conn.close()
        
        return jsonify(status_summary)
        
    except Exception as e:
        logger.error(f"Error getting reconciliation status: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/reports/budget-vs-actual', methods=['GET'])
def budget_vs_actual():
    """Get budget vs actual report"""
    try:
        fiscal_year = request.args.get('fiscal_year', type=int)
        
        conn = get_db_connection()
        
        query = """
        SELECT * FROM dwh.vw_budget_vs_actual
        WHERE fiscal_year = %s
        ORDER BY variance_pct DESC
        """
        
        df = pd.read_sql(query, conn, params=(fiscal_year,))
        conn.close()
        
        return jsonify(df.to_dict('records'))
        
    except Exception as e:
        logger.error(f"Error generating budget vs actual: {str(e)}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002, debug=True)
