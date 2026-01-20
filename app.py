import streamlit as st
import db
import logic
import datetime

st.set_page_config(page_title="Expense Tracker", layout="wide")

# Initialize DB
db.init_db()

st.title("Expense Tracking System")

menu = ["Add Expense", "Manage Budget", "View Reports"]
choice = st.sidebar.selectbox("Menu", menu)

if choice == "Add Expense":
    st.header("Add New Expense")
    
    col1, col2 = st.columns(2)
    with col1:
        date = st.date_input("Date", datetime.date.today())
        main_category = st.selectbox("Main Category", logic.CATEGORY_ORDER)
        
        sub_options = logic.SUB_CATEGORIES.get(main_category, [])
        sub_category = None
        if sub_options:
            sub_category = st.selectbox("Sub Category", sub_options)

    with col2:
        amount = st.number_input("Amount", min_value=0.0, step=0.01, format="%.2f")
        description = st.text_input("Description")

    if st.button("Add Expense"):
        if main_category and amount > 0:
            db.add_expense(date.isoformat(), main_category, sub_category, description, amount)
            st.success("Expense Added Successfully!")
        else:
            st.error("Please enter valid amount.")

elif choice == "Manage Budget":
    st.header("Manage Quarterly Budget")
    
    col1, col2 = st.columns(2)
    with col1:
        year = st.number_input("Year", min_value=2000, max_value=2100, value=datetime.date.today().year)
    with col2:
        quarter = st.selectbox("Quarter", [1, 2, 3, 4])
        
    current_budget = db.get_budget(year, quarter)
    st.info(f"Current Budget for {year} Q{quarter}: ${current_budget:,.2f}")
    
    new_budget = st.number_input("Set New Budget", min_value=0.0, step=100.0, value=current_budget)
    
    if st.button("Update Budget"):
        db.set_budget(year, quarter, new_budget)
        st.success(f"Budget updated for {year} Q{quarter}")

elif choice == "View Reports":
    st.header("Reports")
    
    col1, col2 = st.columns(2)
    with col1:
        year = st.number_input("Year", min_value=2000, max_value=2100, value=datetime.date.today().year)
    with col2:
        quarter = st.selectbox("Quarter", [1, 2, 3, 4])
        
    tab1, tab2 = st.tabs(["Quarterly Detail", "Annual Summary"])
    
    with tab1:
        st.subheader(f"Quarterly Detail - {year} Q{quarter}")
        
        # Get Data
        df, excel_file = logic.generate_quarterly_report(year, quarter)
        
        # Calculate totals
        if not df.empty:
            total_spent = df["Amount"].sum()
        else:
            total_spent = 0.0
            
        budget = db.get_budget(year, quarter)
        
        # Metrics
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Spent", f"${total_spent:,.2f}")
        m2.metric("Budget", f"${budget:,.2f}")
        delta = budget - total_spent
        m3.metric("Remaining", f"${delta:,.2f}", delta_color="normal")
        
        # Warning
        if budget > 0 and total_spent > budget:
            st.error(f"⚠️ Warning: Budget exceeded! Spent: ${total_spent:,.2f} / Budget: ${budget:,.2f}")
            
        st.dataframe(df, use_container_width=True)
        
        st.download_button(
            label="Export Quarterly Report to Excel",
            data=excel_file,
            file_name=f"expense_detail_{year}Q{quarter}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    with tab2:
        st.subheader(f"Annual Summary - {year}")
        
        df_summary, excel_file_annual = logic.generate_annual_report(year)
        
        st.dataframe(df_summary, use_container_width=True)
        
        st.download_button(
            label="Export Annual Report to Excel",
            data=excel_file_annual,
            file_name=f"{year}_expense_summary.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
