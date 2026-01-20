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

    # Check for new columns and add them if missing
    c.execute("PRAGMA table_info(expenses)")
    columns = [info[1] for info in c.fetchall()]

    if "main_category" not in columns:
        c.execute("ALTER TABLE expenses ADD COLUMN main_category TEXT")

    if "sub_category" not in columns:
        c.execute("ALTER TABLE expenses ADD COLUMN sub_category TEXT")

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

def add_expense(date, main_category, sub_category, description, amount):
    conn = get_connection()
    c = conn.cursor()

    # Backward compatibility for category field
    category = main_category
    if sub_category:
        category = f"{main_category} - {sub_category}"

    c.execute('''INSERT INTO expenses (date, category, main_category, sub_category, description, amount)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (date, category, main_category, sub_category, description, amount))
    conn.commit()
    conn.close()

def get_expenses_by_range(start_date, end_date):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM expenses WHERE date >= ? AND date <= ? ORDER BY date', (start_date, end_date))
    rows = c.fetchall()
    conn.close()
    return rows

def update_expense(id, date, main_category, sub_category, description, amount):
    conn = get_connection()
    c = conn.cursor()

    # Backward compatibility for category field
    category = main_category
    if sub_category:
        category = f"{main_category} - {sub_category}"

    c.execute('''
        UPDATE expenses
        SET date = ?, category = ?, main_category = ?, sub_category = ?, description = ?, amount = ?
        WHERE id = ?
    ''', (date, category, main_category, sub_category, description, amount, id))
    conn.commit()
    conn.close()

def delete_expense(id):
    conn = get_connection()
    c = conn.cursor()
    c.execute('DELETE FROM expenses WHERE id = ?', (id,))
    conn.commit()
    conn.close()

def set_budget(year, quarter, amount):
    conn = get_connection()
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO budgets (year, quarter, amount) VALUES (?, ?, ?)',
              (year, quarter, amount))
    conn.commit()
    conn.close()

def delete_budget(year, quarter):
    conn = get_connection()
    c = conn.cursor()
    c.execute('DELETE FROM budgets WHERE year = ? AND quarter = ?', (year, quarter))
    conn.commit()
    conn.close()

def get_budget(year, quarter):
    conn = get_connection()
    c = conn.cursor()
    c.execute('SELECT amount FROM budgets WHERE year = ? AND quarter = ?', (year, quarter))
    row = c.fetchone()
    conn.close()
    return row['amount'] if row else 0.0
