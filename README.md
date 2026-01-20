# Expense Tracking System

A simple, local expense tracking application built with Python and Streamlit.

## Features

- **Add Expenses**: Input date, category, description, and amount.
- **Manage Budget**: Set quarterly budgets and track spending.
- **View Reports**:
    - **Quarterly View**: detailed list of expenses with budget comparison.
    - **Annual View**: summary of expenses by category across quarters.
- **Excel Export**: Export reports to professionally formatted Excel files.
- **Data Persistence**: Uses a local SQLite database (`expenses.db`).

## Setup

1.  **Install Python 3.8+**
2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

1.  **Run the Application**:
    ```bash
    streamlit run app.py
    ```
2.  **Open in Browser**: The application will open in your default web browser (usually http://localhost:8501).

## Project Structure

- `app.py`: Main application interface (Streamlit).
- `db.py`: Database handling (SQLite).
- `logic.py`: Business logic and Excel generation.
- `requirements.txt`: Python dependencies.
- `expenses.db`: SQLite database file (created automatically).
