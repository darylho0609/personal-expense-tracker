import pandas as pd
import streamlit as st

from database.accounts import get_accounts
from database.transactions import (
    delete_transaction_by_id,
    get_transactions,
    get_transaction_by_id,
    update_transaction
)
from streamlit_app.ui.components import page_header, section_header

CATEGORIES = {
    "Income": [
        "Allowance",
        "Scholarship",
        "Salary",
        "Other Income"
    ],
    "Expense": [
        "Food",
        "Beverage",
        "Transport",
        "Entertainment",
        "Other Expense"
    ]
}


def format_amount(value):

    digits = "".join(filter(str.isdigit, value))

    if digits == "":
        return "0.00"

    return f"{int(digits) / 100:.2f}"


def update_edit_amount():

    st.session_state.edit_amount_input = format_amount(
        st.session_state.edit_amount_input
    )


def handle_edit_type_change():

    new_type = st.session_state.edit_transaction_type
    options  = CATEGORIES.get(new_type, [])

    if st.session_state.edit_category not in options:
        st.session_state.edit_category = options[0] if options else ""


def cancel_edit_confirmation():
    st.session_state.edit_pending_confirmation = False


@st.dialog("Edit Transaction", icon = ":material/edit:", width = "large")
def edit_transaction_dialog(
    transaction_id,
    current_type,
    current_category,
    current_amount,
    current_date,
    current_description,
    current_account_id,
    current_account_name
):

    # Load the selected transaction into the edit form whenever
    # the selection changes or the form was just saved/reset.

    if (
        st.session_state.get("edit_loaded_id") != transaction_id
        or st.session_state.get("reset_edit_form", False)
    ):
        st.session_state.edit_transaction_type  = current_type
        st.session_state.edit_category          = current_category
        st.session_state.edit_amount_input      = f"{float(current_amount):.2f}"
        st.session_state.edit_transaction_date  = current_date
        st.session_state.edit_description       = current_description or ""
        st.session_state.edit_account_id        = current_account_id

        st.session_state.edit_validation_attempted = False
        st.session_state.edit_pending_confirmation = False
        st.session_state.reset_edit_form           = False
        st.session_state.edit_loaded_id            = transaction_id

    col1, col2 = st.columns(2)

    with col1, st.container(key = "edit_transaction_type_container"):
        edit_type = st.selectbox(
            "Transaction Type",
            ["Income", "Expense"],
            key        = "edit_transaction_type",
            on_change  = handle_edit_type_change
        )

    with col2:
        edit_category_options = list(CATEGORIES.get(edit_type, []))

        if (
            edit_type == current_type
            and current_category
            and current_category not in edit_category_options
        ):
            edit_category_options.insert(0, current_category)

        with st.container(key = "edit_category_container"):
            edit_category = st.selectbox(
                "Category",
                edit_category_options if edit_category_options else [""],
                key = "edit_category"
            )

    col3, col4 = st.columns(2)

    with col3, st.container(key = "edit_amount_input_container"):
        edit_amount_input = st.text_input(
            "Amount (RM)",
            placeholder = "0.00",
            key         = "edit_amount_input",
            on_change   = update_edit_amount
        )

    with col4:
        edit_date = st.date_input(
            "Transaction Date",
            key = "edit_transaction_date"
        )

    accounts = get_accounts(include_inactive=True) or []
    account_options = [
        account for account in accounts
        if account["is_active"]
        or account["account_id"] == current_account_id
    ]

    if all(
        account["account_id"] != current_account_id
        for account in account_options
    ):
        account_options.append({
            "account_id": current_account_id,
            "account_name": current_account_name,
            "is_active": False,
        })

    account_names = {
        account["account_id"]: account["account_name"]
        for account in account_options
    }
    account_active = {
        account["account_id"]: account["is_active"]
        for account in account_options
    }

    def format_edit_account(account_id):
        name = account_names.get(account_id, str(account_id))
        if not account_active.get(account_id, True):
            return f"{name} (Archived)"
        return name

    with st.container(key = "edit_account_container"):
        edit_account_id = st.selectbox(
            "Account",
            options = [account["account_id"] for account in account_options],
            format_func = format_edit_account,
            key = "edit_account_id"
        )

    edit_description = st.text_input(
        "Description",
        placeholder = "Enter transaction details...",
        key         = "edit_description"
    )

    edit_amount = float(edit_amount_input) if edit_amount_input else 0.00

    edit_type_invalid     = edit_type == ""
    edit_category_invalid = edit_category == ""
    edit_amount_invalid   = edit_amount <= 0
    edit_account_invalid  = edit_account_id is None

    def show_edit_validation():
        st.session_state.edit_validation_attempted = True

    if st.button(
        "Save Changes",
        key      = "save_edit_button",
        on_click = show_edit_validation
    ):
        is_valid = not (
            edit_type_invalid or
            edit_category_invalid or
            edit_amount_invalid or
            edit_account_invalid
        )

        if is_valid:
            st.session_state.edit_pending_confirmation = True
        else:
            st.error("Please complete all required fields.")

    if st.session_state.get("edit_pending_confirmation", False):

        st.warning("Are you sure you want to update this transaction?")

        confirm_col1, confirm_col2 = st.columns(2)

        with confirm_col1:
            if st.button("Yes, update", key = "confirm_edit_button"):

                success = update_transaction(
                    transaction_id,
                    edit_type,
                    edit_category,
                    edit_amount,
                    edit_date,
                    edit_description,
                    edit_account_id
                )

                if success:
                    st.session_state.edit_pending_confirmation = False
                    st.session_state.edit_validation_attempted = False
                    st.session_state.edit_success              = True
                    st.session_state.reset_edit_form           = True
                    st.rerun()
                else:
                    st.error("Failed to update transaction.")

        with confirm_col2:
            st.button(
                "No, cancel",
                key      = "cancel_edit_button",
                on_click = cancel_edit_confirmation
            )

    edit_error_selectors = []

    if st.session_state.get("edit_validation_attempted", False):

        if edit_type_invalid:
            edit_error_selectors.append(
                ".st-key-edit_transaction_type_container "
                "[data-testid = 'stSelectbox'] "
                ".react-aria-ComboBox [role = 'group']"
            )

        if edit_category_invalid:
            edit_error_selectors.append(
                ".st-key-edit_category_container "
                "[data-testid = 'stSelectbox'] "
                ".react-aria-ComboBox [role = 'group']"
            )

        if edit_amount_invalid:
            edit_error_selectors.append(
                ".st-key-edit_amount_input_container "
                "[data-testid='stTextInput'] input"
            )

        if edit_account_invalid:
            edit_error_selectors.append(
                ".st-key-edit_account_container "
                "[data-testid = 'stSelectbox'] "
                ".react-aria-ComboBox [role = 'group']"
            )

    if edit_error_selectors:

        edit_css = ", ".join(edit_error_selectors)

        st.markdown(
            f"""
            <style>
            {edit_css} {{
                border: 2px solid red !important;
                border-radius: 0.5rem;
            }}
            </style>
            """,
            unsafe_allow_html = True
        )


@st.dialog("Delete Transaction", icon = ":material/delete:", width = "small")
def delete_transaction_dialog(transaction_id):

    selected_transaction = get_transaction_by_id(int(transaction_id))

    if selected_transaction is None:
        st.error("Unable to load the selected transaction.")
        return

    (
        transaction_id,
        transaction_type,
        category,
        amount,
        transaction_date,
        description,
        account_id,
        account_name
    ) = selected_transaction

    st.warning("Are you sure you want to delete this transaction?")

    st.markdown(
        f"""
        - **ID:** {transaction_id}
        - **Type:** {transaction_type}
        - **Category:** {category}
        - **Account:** {account_name or '-'}
        - **Amount:** RM {float(amount):.2f}
        - **Date:** {pd.to_datetime(transaction_date).strftime('%d %b %Y')}
        - **Description:** {description or '-'}
        """
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Yes, delete",
            key  = "confirm_delete_button",
            type = "primary"
        ):
            if delete_transaction_by_id(int(transaction_id)):
                st.session_state.delete_success = True
                st.rerun()
            else:
                st.error("Failed to delete transaction.")

    with col2:
        if st.button("No, cancel", key = "cancel_delete_button"):
            st.rerun()


def open_edit_transaction(transaction_id):

    selected_transaction = get_transaction_by_id(int(transaction_id))

    if selected_transaction is None:
        st.session_state.edit_load_error = True
        return

    (
        transaction_id,
        current_type,
        current_category,
        current_amount,
        current_date,
        current_description,
        current_account_id,
        current_account_name
    ) = selected_transaction

    current_date = pd.to_datetime(current_date).date()

    st.session_state.edit_loaded_id = None

    edit_transaction_dialog(
        transaction_id,
        current_type,
        current_category,
        current_amount,
        current_date,
        current_description,
        current_account_id,
        current_account_name
    )


def transaction_history(df):

    page_header(
        "Transaction History",
        "receipt_long",
        "Review, filter and manage your transactions.",
    )

    # Filter Transactions

    with st.container(border = True, key = "card_history_filters"):

        section_header(
            "Filter Transactions",
            icon = "filter_list",
        )

        col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1, 1.45])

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

    section_header(
        "Transactions Details",
        icon     = "table_rows",
        subtitle = f"Showing {len(history_df)} transactions",
    )

    if not history_df.empty:

        display_df = history_df[[
            "ID",
            "Transaction Type",
            "Category",
            "Account",
            "Amount",
            "Date",
            "Description"
        ]].copy()
        display_df["Actions"] = [
            [":material/edit: Edit", ":material/delete: Delete"]
            for _ in range(len(display_df))
        ]

        def handle_transaction_action():
            click = st.session_state.get("transaction_action_click")

            if click is None:
                return

            row_index = click["row"]
            label     = click["label"]

            transaction_id = history_df.iloc[row_index]["ID"]

            if "Edit" in label:
                open_edit_transaction(transaction_id)
            elif "Delete" in label:
                delete_transaction_dialog(int(transaction_id))

        with st.container(border = True, key = "card_history_table"):
            st.dataframe(
                display_df,
                column_config       = {
                    "Amount": st.column_config.NumberColumn(
                        "Amount (RM)",
                        format = "RM %.2f"
                    ),
                    "Actions": st.column_config.ButtonColumn(
                        "",
                        width     = "small",
                        alignment = "center",
                        type      = "tertiary",
                        on_click  = handle_transaction_action,
                        key       = "transaction_action_click"
                    )
                },
                width      = "stretch",
                hide_index = True
            )

    else:
        st.info("No transactions available.")

    if st.session_state.pop("edit_load_error", False):
        st.error("Unable to load the selected transaction.")

    if st.session_state.get("edit_success", False):
        st.success("Transaction updated successfully!")
        st.session_state.edit_success = False

    if st.session_state.get("delete_success", False):
        st.success("Transaction deleted successfully!")
        st.session_state.delete_success = False


transactions = get_transactions()

if transactions is None:
    st.error("Failed to retrieve transactions.")
    st.stop()

df = pd.DataFrame.from_records(
    transactions,
    columns = [
        "ID",
        "Transaction Type",
        "Category",
        "Amount",
        "Date",
        "Description",
        "Account ID",
        "Account"
    ]
)

transaction_history(df)