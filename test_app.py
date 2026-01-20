import unittest
import db
import logic
import pandas as pd
import os
import io

class TestExpenseTracker(unittest.TestCase):
    
    def setUp(self):
        # Use a separate DB for testing
        db.DB_FILE = "test_expenses.db"
        if os.path.exists(db.DB_FILE):
            os.remove(db.DB_FILE)
        db.init_db()

    def tearDown(self):
        if os.path.exists("test_expenses.db"):
            os.remove("test_expenses.db")

    def test_add_and_get_expenses(self):
        db.add_expense("2025-01-15", "Food", None, "Lunch", 20.50)
        db.add_expense("2025-01-20", "Transport", None, "Taxi", 15.00)
        
        rows = db.get_expenses_by_range("2025-01-01", "2025-01-31")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['amount'], 20.50)

    def test_budget(self):
        db.set_budget(2025, 1, 1000.0)
        budget = db.get_budget(2025, 1)
        self.assertEqual(budget, 1000.0)
        
        # Test default
        budget = db.get_budget(2025, 2)
        self.assertEqual(budget, 0.0)

    def test_excel_generation_quarterly(self):
        db.add_expense("2025-02-15", "Office", None, "Paper", 50.00)
        
        df, excel_bytes = logic.generate_quarterly_report(2025, 1)
        
        # Check DataFrame
        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]['Main Category'], "Office")
        
        # Check Excel Bytes
        self.assertTrue(excel_bytes.getbuffer().nbytes > 0)
        
        # Try reading it back
        excel_bytes.seek(0)
        # Title is at row 0, Empty at row 1, Headers at row 2.
        df_read = pd.read_excel(excel_bytes, sheet_name='Expense Detail', header=2)
        self.assertIn("Date", df_read.columns)
        self.assertIn("Office", df_read["Main Category"].values)

    def test_excel_generation_annual(self):
        db.add_expense("2025-01-10", "Rent", None, "Jan Rent", 1000.0)
        db.add_expense("2025-04-10", "Rent", None, "Apr Rent", 1000.0)
        
        df, excel_bytes = logic.generate_annual_report(2025)
        
        self.assertEqual(len(df), 1) # One category "Rent"
        self.assertEqual(df.iloc[0]['Q1'], 1000.0)
        self.assertEqual(df.iloc[0]['Q2'], 1000.0)
        self.assertEqual(df.iloc[0]['Total'], 2000.0)
        
        # Check Excel
        self.assertTrue(excel_bytes.getbuffer().nbytes > 0)
        
        excel_bytes.seek(0)
        df_read = pd.read_excel(excel_bytes, sheet_name='Annual Summary', header=2)
        self.assertIn("Main Category", df_read.columns)
        self.assertIn("Rent", df_read["Main Category"].values)

if __name__ == '__main__':
    unittest.main()
