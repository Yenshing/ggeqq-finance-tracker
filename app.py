import streamlit as st
import db
import logic
import datetime
import pandas as pd

st.set_page_config(page_title="Expense Tracker", layout="wide")

# Initialize DB
db.init_db()

st.title("Expense Tracking System")

menu = ["Manage Expenses", "Manage Budget", "View Reports"]
choice = st.sidebar.selectbox("Menu", menu)

if choice == "Manage Expenses":
    st.header("Manage Expenses")
    
    tab1, tab2 = st.tabs(["Add Expense", "Edit/Delete Expense"])

    with tab1:
        st.subheader("Add New Expense")
        col1, col2 = st.columns(2)
        with col1:
            date = st.date_input("Date", datetime.date.today(), key="add_date")
            main_category = st.selectbox("Main Category", logic.CATEGORY_ORDER, key="add_main")

            sub_options = logic.SUB_CATEGORIES.get(main_category, [])
            sub_category = None
            if sub_options:
                sub_category = st.selectbox("Sub Category", sub_options, key="add_sub")

        with col2:
            amount = st.number_input("Amount", min_value=0.0, step=1.0, format="%d", key="add_amount")
            description = st.text_input("Description", key="add_desc")
        
        if st.button("Add Expense", key="add_btn"):
            if main_category and amount > 0:
                db.add_expense(date.isoformat(), main_category, sub_category, description, amount)
                st.success("Expense Added Successfully!")
            else:
                st.error("Please enter valid amount.")

    with tab2:
        st.subheader("Edit or Delete Existing Expense")

        # Filter
        f_col1, f_col2 = st.columns(2)
        with f_col1:
            start_date = st.date_input("Start Date", datetime.date.today().replace(day=1), key="filter_start")
        with f_col2:
            end_date = st.date_input("End Date", datetime.date.today(), key="filter_end")

        rows = db.get_expenses_by_range(start_date.isoformat(), end_date.isoformat())

        if rows:
            # Create a list for the selectbox
            # Option format: "ID | Date | Category | Amount"
            options = {f"{row['id']} | {row['date']} | {row['category']} | ${row['amount']:,.0f}": row for row in rows}
            selected_option = st.selectbox("Select Expense to Edit/Delete", list(options.keys()), key="select_edit")

            if selected_option:
                selected_row = options[selected_option]
                st.markdown("---")
                st.write(f"**Selected Expense ID:** {selected_row['id']}")

                # Edit Form
                e_col1, e_col2 = st.columns(2)
                with e_col1:
                    edit_date = st.date_input("Date", datetime.date.fromisoformat(selected_row['date']), key="edit_date")

                    # Set default index for main category
                    curr_main = selected_row['main_category'] if selected_row['main_category'] else logic.CATEGORY_ORDER[0]
                    try:
                        main_idx = logic.CATEGORY_ORDER.index(curr_main)
                    except ValueError:
                        main_idx = 0

                    edit_main = st.selectbox("Main Category", logic.CATEGORY_ORDER, index=main_idx, key="edit_main")

                    sub_options = logic.SUB_CATEGORIES.get(edit_main, [])
                    edit_sub = None
                    if sub_options:
                        # Try to find current sub category index
                        curr_sub = selected_row['sub_category']
                        try:
                            sub_idx = sub_options.index(curr_sub)
                        except ValueError:
                            sub_idx = 0
                        edit_sub = st.selectbox("Sub Category", sub_options, index=sub_idx, key="edit_sub")

                with e_col2:
                    edit_amount = st.number_input("Amount", min_value=0.0, step=1.0, value=float(selected_row['amount']), format="%d", key="edit_amount")
                    edit_desc = st.text_input("Description", value=selected_row['description'] if selected_row['description'] else "", key="edit_desc")

                col_up, col_del = st.columns(2)
                with col_up:
                    if st.button("Update Expense", key="update_btn"):
                        db.update_expense(selected_row['id'], edit_date.isoformat(), edit_main, edit_sub, edit_desc, edit_amount)
                        st.success("Expense Updated!")
                        st.rerun()

                with col_del:
                    if st.button("Delete Expense", type="primary", key="delete_btn"):
                        db.delete_expense(selected_row['id'])
                        st.success("Expense Deleted!")
                        st.rerun()
        else:
            st.info("No expenses found in this date range.")

elif choice == "Manage Budget":
    st.header("Manage Quarterly Budget")
    
    col1, col2 = st.columns(2)
    with col1:
        year = st.number_input("Year", min_value=2000, max_value=2100, value=datetime.date.today().year)
    with col2:
        quarter = st.selectbox("Quarter", [1, 2, 3, 4])
        
    # Add Category Selection
    budget_category = st.selectbox("Budget Category", logic.CATEGORY_ORDER, key="budget_cat")

    current_budget = db.get_budget(year, quarter, budget_category)
    st.info(f"Current Budget for {year} Q{quarter} ({budget_category}): ${current_budget:,.0f}")
    
    new_budget = st.number_input("Set New Budget", min_value=0.0, step=100.0, value=current_budget, format="%d")
    
    b_col1, b_col2 = st.columns(2)
    with b_col1:
        if st.button("Update Budget"):
            db.set_budget(year, quarter, budget_category, new_budget)
            st.success(f"Budget updated for {year} Q{quarter} - {budget_category}")
            st.rerun()

    with b_col2:
        if current_budget > 0:
            if st.button("Delete Budget", type="primary"):
                db.delete_budget(year, quarter, budget_category)
                st.success("Budget deleted!")
                st.rerun()

    st.markdown("---")
    st.subheader(f"Annual Budget Overview - {year}")
    annual_budgets = db.get_budgets_by_year(year)
    if annual_budgets:
        df_budgets = pd.DataFrame(annual_budgets)
        # Pivot: Index=Category, Columns=Quarter, Values=Amount
        df_pivot = df_budgets.pivot_table(index="category", columns="quarter", values="amount", aggfunc="sum", fill_value=0)
        # Rename columns to Q1, Q2, etc.
        df_pivot.columns = [f"Q{c}" for c in df_pivot.columns]
        # Sort index by CATEGORY_ORDER
        # ... logic for sorting ...
        # Reuse logic from logic.py or simple map
        main_order = {name: i for i, name in enumerate(logic.CATEGORY_ORDER)}
        df_pivot["_rank"] = df_pivot.index.map(lambda x: main_order.get(x, 999))
        df_pivot = df_pivot.sort_values("_rank").drop(columns=["_rank"])

        st.dataframe(df_pivot.style.format("{:,.0f}"), use_container_width=True)
    else:
        st.info("No budgets set for this year.")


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
        
        # Budget Summary
        st.markdown("### Budget vs Actual")
        df_summary = logic.generate_budget_summary(year, quarter)
        
        # Calculate totals from summary
        total_budget = 0.0
        total_spent = 0.0
        
        if not df_summary.empty:
            total_budget = df_summary["Budget"].sum()
            total_spent = df_summary["Actual"].sum()

            # Styling
            def color_net(val):
                color = 'green' if val > 0 else 'red' if val < 0 else 'black'
                return f'color: {color}'

            st.dataframe(
                df_summary.style.format("{:,.0f}", subset=["Budget", "Actual", "Net"])
                          .map(color_net, subset=["Net"]),
                use_container_width=True
            )
        else:
            st.info("No budget or expense data for this quarter.")

        # Metrics
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Spent", f"${total_spent:,.0f}")
        m2.metric("Total Budget", f"${total_budget:,.0f}")
        delta = total_budget - total_spent
        m3.metric("Remaining", f"${delta:,.0f}", delta_color="normal")
        
        if total_budget > 0 and total_spent > total_budget:
             st.error(f"⚠️ Warning: Total Budget exceeded! Spent: ${total_spent:,.0f} / Budget: ${total_budget:,.0f}")

        st.markdown("---")
        st.markdown("### Detailed Expenses")

        # Get Data (Detailed)
        df, excel_file = logic.generate_quarterly_report(year, quarter)

        st.dataframe(df.style.format("{:,.0f}", subset=["Amount"]), use_container_width=True)
        
        st.download_button(
            label="Export Quarterly Report to Excel",
            data=excel_file,
            file_name=f"expense_detail_{year}Q{quarter}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    with tab2:
        st.subheader(f"Annual Summary - {year}")
        
        df_summary, excel_file_annual = logic.generate_annual_report(year)
        
        # Format columns Q1..Q4, Total
        cols_to_format = [c for c in ["Q1", "Q2", "Q3", "Q4", "Total"] if c in df_summary.columns]
        st.dataframe(df_summary.style.format("{:,.0f}", subset=cols_to_format), use_container_width=True)
        
        st.download_button(
            label="Export Annual Report to Excel",
            data=excel_file_annual,
            file_name=f"{year}_expense_summary.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
