import pandas as pd
import streamlit as st

from database.transactions import (
    get_transactions,
    get_transaction_by_id
)


def transaction_history(df):

    st.markdown(
        "<h2 style = 'text-align: center;'>Transaction History</h2>",
        unsafe_allow_html = True
    )

    # Filter Transactions

    st.subheader("Filter Transactions")

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        id_filter_type = st.selectbox(
            "ID Filter",
            ["All", "Single", "Range"],
            key = "id_filter_type"
        )
        
        if id_filter_type == "Single":
            id_single = st.number_input(
                "Enter Transaction ID",
                min_value = 1,
                max_value = int(df["ID"].max()),
                step      = 1,
                key       = "id_single"
            )

        elif id_filter_type == "Range":
            id_min, id_max = st.columns(2)

            with id_min:
                id_lower = st.number_input(
                    "Min",
                    min_value = 1,
                    max_value = int(df["ID"].max()),
                    step      = 1,
                    key       = "id_lower"
                )

            with id_max:
                id_upper = st.number_input(
                    "Max",
                    min_value = 1,
                    max_value = int(df["ID"].max()),
                    step      = 1,
                    key       = "id_upper"
                )

    with col2:
        transaction_type_options = ["All"] + sorted(df["Transaction Type"].unique().tolist())

        transaction_type_filter = st.selectbox(
            "Transaction Type",
            transaction_type_options
        )

    with col3:
        if transaction_type_filter == "All":
            category_source = df
        
        else:
            category_source = df[
                df["Transaction Type"] == transaction_type_filter
            ]
        
        category_options = ["All"] + sorted(
            category_source["Category"].unique().tolist()
        )

        category_filter = st.selectbox(
            "Category",
            category_options
        )

    with col4:
        amount_filter_type = st.selectbox(
            "Amount Filter",
            ["All", "Single", "Range"],
            key = "amount_filter_type"
        )
        
        if amount_filter_type == "Single":
            amount_single = st.number_input(
                "Enter Amount (RM)",
                min_value = 0.00,
                step      = 0.01,
                format    = "%.2f",
                key       = "amount_single"
            )

        elif amount_filter_type == "Range":
            amount_min, amount_max = st.columns(2)

            with amount_min:
                amount_lower = st.number_input(
                    "Min (RM)",
                    min_value = 0.00,
                    step      = 0.01,
                    format    = "%.2f",
                    key       = "amount_lower"
                )

            with amount_max:
                amount_upper = st.number_input(
                    "Max (RM)",
                    min_value = 0.00,
                    step      = 0.01,
                    format    = "%.2f",
                    key       = "amount_upper"
                )

    with col5:
        date_min = df["Date"].min()
        date_max = df["Date"].max()

        date_range = st.date_input(
            "Transaction Date Range",
            value = (date_min, date_max),
            key = "date_range"
        )
    
    # Filtering

    history_df = df.copy()

    if id_filter_type == "Single":
        history_df = history_df[
            history_df["ID"] == id_single
        ]

    elif id_filter_type == "Range":
        if id_lower > id_upper:
            st.warning("Minimum ID cannot exceed Maximum ID.")
            
        else:
            history_df = history_df[
                (history_df["ID"] >= id_lower) &
                (history_df["ID"] <= id_upper)
            ]

    if transaction_type_filter != "All":
        history_df = history_df[
            history_df["Transaction Type"] == transaction_type_filter
        ]

    if category_filter != "All":
        history_df = history_df[
            history_df["Category"] == category_filter
        ]

    if amount_filter_type == "Single":
        history_df = history_df[
            history_df["Amount"] == amount_single
        ]

    elif amount_filter_type == "Range":
        if amount_lower > amount_upper:
            st.warning("Minimum Amount cannot exceed Maximum Amount.")

        else:
            history_df = history_df[
                (history_df["Amount"] >= amount_lower) &
                (history_df["Amount"] <= amount_upper)
            ]

    if len(date_range) == 2:
        start_date, end_date = date_range

        history_df["Date"] = pd.to_datetime(history_df["Date"]).dt.date

        history_df = history_df[
            (history_df["Date"] >= start_date) &
            (history_df["Date"] <= end_date)
        ]

    # Display

    st.subheader("Transactions Details")

    st.caption(f"Showing {len(history_df)} transactions")

    st.dataframe(
        history_df,
        column_config       = {
            "Amount": st.column_config.NumberColumn(
                "Amount (RM)",
                format = "RM %.2f"
            )
        },
        use_container_width = True,
        hide_index          = True
    )

    st.subheader("Edit Transactions")

    if not history_df.empty:

        selected_id = st.selectbox(
            "Get Specified Transaction",
            options = history_df["ID"],
            format_func = lambda x: (
                f"ID {x} | "
                f"{history_df.loc[history_df['ID'] == x, 'Date'].iloc[0]:%d %b %Y} | "
                f"{history_df.loc[history_df['ID'] == x, 'Transaction Type'].iloc[0]} | "
                f"{history_df.loc[history_df['ID'] == x, 'Category'].iloc[0]} | "
                f"RM{history_df.loc[history_df['ID'] == x, 'Amount'].iloc[0]:.2f}"
            )
        )

        selected_transaction = get_transaction_by_id(int(selected_id))

        with st.container(border=True):
        
            st.markdown("#### Selected Transaction Details")

            selected_df = pd.DataFrame(
                [tuple(selected_transaction)],
                columns = [
                    "ID",
                    "Transaction Type",
                    "Category",
                    "Amount",
                    "Date",
                    "Description"
                ]
            )

            st.dataframe(
                selected_df,
                column_config = {
                    "Amount": st.column_config.NumberColumn(
                        "Amount (RM)",
                        format = "RM %.2f"
                    )
                },
                use_container_width = True,
                hide_index = True
            )

    else:
        st.info("No transactions available.")


transactions = get_transactions()

df = pd.DataFrame.from_records(
    transactions,
    columns = [
        "ID",
        "Transaction Type",
        "Category",
        "Amount",
        "Date",
        "Description"
    ]
)

transaction_history(df)