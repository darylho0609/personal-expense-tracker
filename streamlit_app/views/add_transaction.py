import streamlit as st

from database.transactions import insert_transaction
from streamlit_app.ui.components import page_header


def format_amount(value):

    digits = "".join(filter(str.isdigit, value))

    if digits == "":
        return "0.00"

    return f"{int(digits) / 100:.2f}"


def update_amount():

    st.session_state.amount_input = format_amount(
        st.session_state.amount_input
    )


def add_transaction():
    
    if "validation_attempted" not in st.session_state:
        st.session_state.validation_attempted = False

    if "pending_confirmation" not in st.session_state:
        st.session_state.pending_confirmation = False

    if st.session_state.get("reset_transaction", False):

        st.session_state.transaction_type = ""
        st.session_state.category         = ""
        st.session_state.amount_input     = ""
        st.session_state.description      = ""
        
        st.session_state.validation_attempted = False
        st.session_state.reset_transaction    = False

    page_header(
        "Add Transaction",
        "add",
        "Record a new income or expense transaction.",
    )

    categories = {
        "": [""],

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

    with st.container(border = True, key = "card_add_form"):

        with st.container(key = "transaction_type_container"):
            transaction_type = st.selectbox(
                "Transaction Type",
                ["", "Income", "Expense"],
                key = "transaction_type"
            )

        category_options = (
            [""] + categories[transaction_type]
            if transaction_type != ""
            else [""]
        )

        with st.container(key = "category_container"):
            category = st.selectbox(
                "Category",
                category_options,
                key = "category"
            )

        with st.container(key = "amount_input_container"):
            amount_input = st.text_input(
                "Amount (RM)",
                placeholder = "0.00",
                key         = "amount_input",
                on_change   = update_amount
            )

        transaction_date = st.date_input(
            "Transaction Date",
            key = "transaction_date"
        )

        description = st.text_input(
            "Description",
            placeholder = "Enter transaction details...",
            key         = "description"
        )

        amount = float(amount_input) if amount_input else 0.00

        type_invalid = transaction_type == ""

        category_invalid = category == ""

        amount_input_invalid = amount <= 0

        def show_validation():
            st.session_state.validation_attempted = True

        if st.button(
                "Save Transaction",
                type     = "primary",
                on_click = show_validation):

            is_valid = not (
                type_invalid or
                category_invalid or
                amount_input_invalid
            )

            if is_valid:
                st.session_state.pending_confirmation = True
                st.rerun()

            else:
                st.error("Please complete all required fields.")

        if st.session_state.pending_confirmation:

            st.warning("Are you sure you want to save this transaction?")

            col1, col2 = st.columns(2)

            with col1:
                if st.button("Yes, save", type = "primary"):

                    success = insert_transaction(
                        transaction_type,
                        category,
                        amount,
                        transaction_date,
                        description
                        )

                    if success:
                        st.session_state.pending_confirmation = False
                        st.session_state.reset_transaction = True
                        st.session_state.save_success = True
                        st.rerun()

                    else:
                        st.error("Failed to save transaction.")

            with col2:
                if st.button("No, cancel"):
                    st.session_state.pending_confirmation = False
                    st.rerun()

        error_selectors = []

        if st.session_state.validation_attempted:

            if type_invalid:
                error_selectors.append(
                    ".st-key-transaction_type_container "
                    "[data-testid = 'stSelectbox'] "
                    ".react-aria-ComboBox [role = 'group']"
                )

            if category_invalid:
                error_selectors.append(
                    ".st-key-category_container "
                    "[data-testid = 'stSelectbox'] "
                    ".react-aria-ComboBox [role = 'group']"
                )

            if amount_input_invalid:
                error_selectors.append(
                    ".st-key-amount_input_container "
                    "[data-testid='stTextInput'] input"
                )

        if error_selectors:

            css = ", ".join(error_selectors)

            st.markdown(
                f"""
                <style>
                {css} {{
                    border: 2px solid var(--ft-expense) !important;
                    border-radius: 0.5rem;
                }}
                </style>
                """,
                unsafe_allow_html=True
            )

        if st.session_state.get("save_success", False):
            st.success("Transaction saved successfully!")
            st.session_state.save_success = False

    st.divider()

add_transaction()
