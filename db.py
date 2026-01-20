import sqlite3

DB_FILE = "expenses.db"

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    # Expenses table
    c.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            amount REAL NOT NULL
        )
    ''')
    # Budgets table
    c.execute('''
        CREATE TABLE IF NOT EXISTS budgets (
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            amount REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        )
    ''')
    conn.commit()
    conn.close()

def add_expense(date, category, description, amount):
    conn = get_connection()
    c = conn.cursor()
    c.execute('INSERT INTO expenses (date, category, description, amount) VALUES (?, ?, ?, ?)',
              (date, category, description, amount))
    conn.commit()
    conn.close()

def get_expenses_by_range(start_date, end_date):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM expenses WHERE date >= ? AND date <= ? ORDER BY date', (start_date, end_date))
    rows = c.fetchall()
    conn.close()
    return rows

def set_budget(year, quarter, amount):
    conn = get_connection()
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO budgets (year, quarter, amount) VALUES (?, ?, ?)',
              (year, quarter, amount))
    conn.commit()
    conn.close()

def get_budget(year, quarter):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT amount FROM budgets WHERE year = ? AND quarter = ?', (year, quarter))
    row = c.fetchone()
    conn.close()
    return row['amount'] if row else 0.0
