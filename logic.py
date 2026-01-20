import pandas as pd
import io
import db
from datetime import date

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
        data.append({
            "Date": row['date'],
            "Category": row['category'],
            "Description": row['description'],
            "Amount": row['amount']
        })
    
    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    # If empty, create empty DF with columns
    if df.empty:
        df = pd.DataFrame(columns=["Date", "Category", "Description", "Amount"])

    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Expense Detail', startrow=2)
        workbook = writer.book
        worksheet = writer.sheets['Expense Detail']
        
        # Add Title
        title_format = workbook.add_format({'bold': True, 'font_size': 14})
        worksheet.write('A1', f'Expense Detail - {year} Q{quarter}', title_format)
        
        # Format Currency
        currency_format = workbook.add_format({'num_format': '$#,##0.00'})
        worksheet.set_column('D:D', 15, currency_format)
        
        # Add Total
        if not df.empty:
            row_idx = len(df) + 3
            worksheet.write(row_idx, 2, 'Total', workbook.add_format({'bold': True}))
            worksheet.write_formula(row_idx, 3, f'=SUM(D4:D{row_idx})', currency_format)
            
        # Adjust column widths
        worksheet.set_column('A:A', 12)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 30)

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
        data.append({
            "Category": row['category'],
            "Quarter": f"Q{q}",
            "Amount": row['amount']
        })
        
    df_raw = pd.DataFrame(data)
    
    if df_raw.empty:
         df_summary = pd.DataFrame(columns=["Category", "Q1", "Q2", "Q3", "Q4", "Total"])
    else:
        # Pivot
        df_summary = df_raw.pivot_table(index="Category", columns="Quarter", values="Amount", aggfunc="sum", fill_value=0)
        # Ensure all quarters exist
        for q in ["Q1", "Q2", "Q3", "Q4"]:
            if q not in df_summary.columns:
                df_summary[q] = 0.0
        
        # Reorder columns
        df_summary = df_summary[["Q1", "Q2", "Q3", "Q4"]]
        
        # Add Total column
        df_summary["Total"] = df_summary.sum(axis=1)
        
        # Reset index to make Category a column
        df_summary.reset_index(inplace=True)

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
        worksheet.set_column('B:F', 15, currency_format)
        
        # Add Grand Total Row
        if not df_summary.empty:
            row_idx = len(df_summary) + 3
            worksheet.write(row_idx, 0, 'Grand Total', workbook.add_format({'bold': True}))
            for col_idx, col_name in enumerate(["Q1", "Q2", "Q3", "Q4", "Total"]):
                col_letter = chr(ord('B') + col_idx) # B, C, D, E, F
                worksheet.write_formula(row_idx, 1 + col_idx, f'=SUM({col_letter}4:{col_letter}{row_idx})', currency_format)

        # Adjust column widths
        worksheet.set_column('A:A', 20)

    output.seek(0)
    return df_summary, output
