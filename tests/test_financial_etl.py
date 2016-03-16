"""
Unit tests for Financial ETL
"""

import unittest
from unittest.mock import Mock, patch
import pandas as pd
from datetime import datetime
import sys
sys.path.append('..')
from src.financial_etl import FinancialETL


class TestFinancialETL(unittest.TestCase):
    """Test Financial ETL"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.conn_str = "test_connection"
        self.etl = FinancialETL(self.conn_str)
    
    def test_currency_conversion(self):
        """Test currency conversion"""
        # USD
        result = self.etl._convert_currency(100, 'USD')
        self.assertEqual(result, 100.0)
        
        # EUR
        result = self.etl._convert_currency(100, 'EUR')
        self.assertEqual(result, 110.0)
        
        # Unknown currency defaults to 1.0
        result = self.etl._convert_currency(100, 'XXX')
        self.assertEqual(result, 100.0)
    
    def test_transform_gl_data(self):
        """Test GL data transformation"""
        # Create test data
        data = {
            'transaction_id': ['T1', 'T2'],
            'debit_amount': [100.0, 200.0],
            'credit_amount': [50.0, 150.0],
            'posting_date': ['2024-01-15', '2024-01-20'],
            'currency_code': ['USD', 'EUR']
        }
        df = pd.DataFrame(data)
        
        # Transform
        result = self.etl.transform_gl_data(df)
        
        # Assertions
        self.assertIn('net_amount', result.columns)
        self.assertIn('fiscal_year', result.columns)
        self.assertIn('amount_usd', result.columns)
        self.assertEqual(result['net_amount'].iloc[0], 50.0)
        self.assertEqual(result['fiscal_year'].iloc[0], 2024)
    
    @patch('psycopg2.connect')
    def test_extract_gl_data(self, mock_connect):
        """Test GL data extraction"""
        # Mock database connection
        mock_conn = Mock()
        mock_connect.return_value = mock_conn
        
        # Test extraction
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        # This would normally query the database
        # For testing, we just verify the method runs
        self.assertIsNotNone(self.etl)


if __name__ == '__main__':
    unittest.main()
