import pandas as pd
import io
import db
from datetime import date

CATEGORY_ORDER = [
    "服務費",
    "據點營運費",
    "個案交通費",
    "專案管理費",
    "開辦設施設備費"
]

SUB_CATEGORIES = {
    "服務費": ["社工員薪資", "教保員薪資", "社工員勞健退", "教保員勞健退"]
}

def get_quarter_dates(year, quarter):
    if quarter == 1:
        return f"{year}-01-01", f"{year}-03-31"
    elif quarter == 2:
        return f"{year}-04-01", f"{year}-06-30"
    elif quarter == 3:
        return f"{year}-07-01", f"{year}-09-30"
    elif quarter == 4:
        return f"{year}-10-01", f"{year}-12-31"
    else:
        raise ValueError("Invalid quarter")

def generate_quarterly_report(year, quarter):
    start_date, end_date = get_quarter_dates(year, quarter)
    rows = db.get_expenses_by_range(start_date, end_date)
    
    data = []
    for row in rows:
        main_cat = row['main_category'] if 'main_category' in row.keys() else row['category']
        sub_cat = row['sub_category'] if 'sub_category' in row.keys() else ""
        if sub_cat is None:
            sub_cat = ""

        data.append({
            "Date": row['date'],
            "Main Category": main_cat,
            "Sub Category": sub_cat,
            "Description": row['description'],
            "Amount": row['amount']
        })
    
    df = pd.DataFrame(data)
    
    # Sort
    if not df.empty:
        main_order = {name: i for i, name in enumerate(CATEGORY_ORDER)}

        def get_sort_key(row):
            m = row["Main Category"]
            s = row["Sub Category"]
            m_idx = main_order.get(m, 999)

            s_idx = 0
            if m in SUB_CATEGORIES and s in SUB_CATEGORIES[m]:
                s_idx = SUB_CATEGORIES[m].index(s)
            elif s:
                s_idx = 999

            return (m_idx, s_idx)

        df["_sort_rank"] = df.apply(get_sort_key, axis=1)
        df = df.sort_values("_sort_rank").drop(columns=["_sort_rank"])

    output = io.BytesIO()
    # If empty, create empty DF with columns
    if df.empty:
        df = pd.DataFrame(columns=["Date", "Main Category", "Sub Category", "Description", "Amount"])

    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Expense Detail', startrow=2)
        workbook = writer.book
        worksheet = writer.sheets['Expense Detail']
        
        # Add Title
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        worksheet.write('A1', f'Expense Detail - {year} Q{quarter}', title_format)
        
        # Format Currency
        currency_format = workbook.add_format({'num_format': '$#,##0.00'})
        worksheet.set_column('E:E', 15, currency_format)
        
        # Add Total
        if not df.empty:
            row_idx = len(df) + 3
            worksheet.write(row_idx, 3, 'Total', workbook.add_format({'bold': True}))
            worksheet.write_formula(row_idx, 4, f'=SUM(E4:E{row_idx})', currency_format)
            
        # Adjust column widths
        worksheet.set_column('A:A', 12)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 20)
        worksheet.set_column('D:D', 30)

    output.seek(0)
    return df, output

def generate_annual_report(year):
    start_date = f"{year}-01-01"
    end_date = f"{year}-12-31"
    rows = db.get_expenses_by_range(start_date, end_date)
    
    data = []
    for row in rows:
        # Determine quarter from date
        d = date.fromisoformat(row['date'])
        q = (d.month - 1) // 3 + 1

        main_cat = row['main_category'] if 'main_category' in row.keys() else row['category']
        sub_cat = row['sub_category'] if 'sub_category' in row.keys() else ""
        if sub_cat is None:
            sub_cat = ""

        data.append({
            "Main Category": main_cat,
            "Sub Category": sub_cat,
            "Quarter": f"Q{q}",
            "Amount": row['amount']
        })
        
    df_raw = pd.DataFrame(data)
    
    if df_raw.empty:
         df_summary = pd.DataFrame(columns=["Main Category", "Sub Category", "Q1", "Q2", "Q3", "Q4", "Total"])
    else:
        # Pivot
        df_summary = df_raw.pivot_table(index=["Main Category", "Sub Category"], columns="Quarter", values="Amount", aggfunc="sum", fill_value=0)
        # Ensure all quarters exist
        for q in ["Q1", "Q2", "Q3", "Q4"]:
            if q not in df_summary.columns:
                df_summary[q] = 0.0
        
        # Reorder columns
        df_summary = df_summary[["Q1", "Q2", "Q3", "Q4"]]
        
        # Add Total column
        df_summary["Total"] = df_summary.sum(axis=1)
        
        # Reset index
        df_summary.reset_index(inplace=True)

        # Sort
        main_order = {name: i for i, name in enumerate(CATEGORY_ORDER)}
        def get_sort_key(row):
            m = row["Main Category"]
            s = row["Sub Category"]
            m_idx = main_order.get(m, 999)

            s_idx = 0
            if m in SUB_CATEGORIES and s in SUB_CATEGORIES[m]:
                s_idx = SUB_CATEGORIES[m].index(s)
            elif s:
                s_idx = 999

            return (m_idx, s_idx)

        df_summary["_sort_rank"] = df_summary.apply(get_sort_key, axis=1)
        df_summary = df_summary.sort_values("_sort_rank").drop(columns=["_sort_rank"])

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_summary.to_excel(writer, index=False, sheet_name='Annual Summary', startrow=2)
        workbook = writer.book
        worksheet = writer.sheets['Annual Summary']
        
        # Add Title
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        worksheet.write('A1', f'Expense Summary - {year}', title_format)
        
        # Format Currency
        currency_format = workbook.add_format({'num_format': '$#,##0.00'})
        worksheet.set_column('C:G', 15, currency_format)
        
        # Add Grand Total Row
        if not df_summary.empty:
            row_idx = len(df_summary) + 3
            worksheet.write(row_idx, 0, 'Grand Total', workbook.add_format({'bold': True}))
            for col_idx, col_name in enumerate(["Q1", "Q2", "Q3", "Q4", "Total"]):
                col_letter = chr(ord('C') + col_idx) # C, D, E, F, G
                worksheet.write_formula(row_idx, 2 + col_idx, f'=SUM({col_letter}4:{col_letter}{row_idx})', currency_format)

        # Adjust column widths
        worksheet.set_column('A:A', 20)
        worksheet.set_column('B:B', 20)

    output.seek(0)
    return df_summary, output

def generate_budget_summary(year, quarter):
    # Get all budgets
    budgets = db.get_budgets(year, quarter)

    # Get all expenses
    start_date, end_date = get_quarter_dates(year, quarter)
    expense_rows = db.get_expenses_by_range(start_date, end_date)

    # Aggregate expenses by Main Category
    expense_totals = {}
    for row in expense_rows:
        main_cat = row['main_category'] if 'main_category' in row.keys() and row['main_category'] else row['category']
        # Fallback if just category string
        if not main_cat and row['category']:
             parts = row['category'].split(' - ')
             main_cat = parts[0]

        if not main_cat:
            main_cat = "Uncategorized"

        expense_totals[main_cat] = expense_totals.get(main_cat, 0.0) + row['amount']

    # Combine Budget and Expense
    all_categories = set(budgets.keys()) | set(expense_totals.keys()) | set(CATEGORY_ORDER)

    data = []

    # Sort
    sorted_cats = [c for c in CATEGORY_ORDER]
    others = [c for c in all_categories if c not in sorted_cats]
    sorted_cats.extend(sorted(others))

    for cat in sorted_cats:
        b_amt = budgets.get(cat, 0.0)
        e_amt = expense_totals.get(cat, 0.0)

        # Keep if it is a standard category or has non-zero values
        if cat in CATEGORY_ORDER or b_amt != 0 or e_amt != 0:
            data.append({
                "Category": cat,
                "Budget": b_amt,
                "Actual": e_amt,
                "Net": b_amt - e_amt
            })

    df = pd.DataFrame(data)
    return df
