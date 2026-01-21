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
        cat = "服務費"
        db.set_budget(2025, 1, cat, 1000.0)
        budget = db.get_budget(2025, 1, cat)
        self.assertEqual(budget, 1000.0)
        
        # Test default
        budget = db.get_budget(2025, 2, cat)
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

    def test_update_and_delete_expense(self):
        # Create
        db.add_expense("2025-05-01", "Service", "Fee", "Test Exp", 100.0)
        rows = db.get_expenses_by_range("2025-05-01", "2025-05-01")
        self.assertEqual(len(rows), 1)
        exp_id = rows[0]['id']

        # Update
        db.update_expense(exp_id, "2025-05-02", "Service", "Fee", "Updated Exp", 200.0)
        rows = db.get_expenses_by_range("2025-05-01", "2025-05-02")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['amount'], 200.0)
        self.assertEqual(rows[0]['description'], "Updated Exp")

        # Delete
        db.delete_expense(exp_id)
        rows = db.get_expenses_by_range("2025-05-01", "2025-05-02")
        self.assertEqual(len(rows), 0)

    def test_delete_budget(self):
        cat = "服務費"
        db.set_budget(2025, 4, cat, 5000.0)
        val = db.get_budget(2025, 4, cat)
        self.assertEqual(val, 5000.0)

        db.delete_budget(2025, 4, cat)
        val = db.get_budget(2025, 4, cat)
        self.assertEqual(val, 0.0)

    def test_budget_summary(self):
        cat = "服務費"
        db.set_budget(2025, 1, cat, 1000.0)
        db.add_expense("2025-01-15", cat, None, "Test", 200.0)

        df = logic.generate_budget_summary(2025, 1)

        # Check that we have rows
        self.assertFalse(df.empty)

        # Find row for the category
        row = df[df["Category"] == cat].iloc[0]
        self.assertEqual(row["Budget"], 1000.0)
        self.assertEqual(row["Actual"], 200.0)
        self.assertEqual(row["Net"], 800.0)

    def test_get_budgets_by_year(self):
        cat1 = "服務費"
        cat2 = "據點營運費"
        db.set_budget(2025, 1, cat1, 1000.0)
        db.set_budget(2025, 2, cat1, 1200.0)
        db.set_budget(2025, 1, cat2, 800.0)

        budgets = db.get_budgets_by_year(2025)

        self.assertEqual(len(budgets), 3)

        # Check content
        # Sort or find
        b1 = next(b for b in budgets if b['quarter'] == 1 and b['category'] == cat1)
        self.assertEqual(b1['amount'], 1000.0)

        b2 = next(b for b in budgets if b['quarter'] == 2 and b['category'] == cat1)
        self.assertEqual(b2['amount'], 1200.0)

if __name__ == '__main__':
    unittest.main()
