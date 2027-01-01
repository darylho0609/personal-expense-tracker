import pandas as pd
import streamlit as st

from core.formatting import format_currency
from database.accounts import (
    ACCOUNT_TYPES,
    AccountError,
    archive_account,
    create_account,
    delete_account,
    get_account_balances,
    get_account_by_id,
    restore_account,
    update_account,
)
from streamlit_app.ui.components import metric_card, page_header, section_header


def set_flash(kind, message):
    st.session_state.account_flash = (kind, message)


def show_flash():
    flash = st.session_state.pop("account_flash", None)

    if flash is None:
        return

    kind, message = flash

    if kind == "success":
        st.success(message)
    elif kind == "warning":
        st.warning(message)
    else:
        st.error(message)


def get_balance_row(account_id):
    balances = get_account_balances(include_inactive=True) or []

    return next(
        (
            row for row in balances
            if row["account_id"] == account_id
        ),
        None,
    )


@st.dialog("Edit Account", icon = ":material/edit:", width = "large")
def edit_account_dialog(account_id):
    account = get_account_by_id(account_id)

    if account is None:
        st.error("Unable to load the selected account.")
        return

    if st.session_state.get("account_edit_loaded_id") != account_id:
        st.session_state.account_edit_name = account["account_name"]
        st.session_state.account_edit_type = account["account_type"]
        st.session_state.account_edit_opening = float(account["opening_balance"])
        st.session_state.account_edit_loaded_id = account_id

    name = st.text_input(
        "Account Name",
        key = "account_edit_name",
    )
    account_type = st.selectbox(
        "Account Type",
        ACCOUNT_TYPES,
        key = "account_edit_type",
    )
    opening_balance = st.number_input(
        "Opening Balance (RM)",
        min_value = -9999999999.99,
        max_value = 9999999999.99,
        step = 0.01,
        format = "%.2f",
        key = "account_edit_opening",
        help = "Opening Balance is the balance before the first recorded transaction.",
    )

    st.caption(
        "Changing Opening Balance changes the current balance. Existing "
        "transactions are not modified."
    )

    if st.button("Save Changes", type = "primary", key = "account_edit_save"):
        try:
            update_account(
                account_id,
                name,
                opening_balance,
                account_type,
            )
        except AccountError as error:
            st.error(str(error))
        else:
            st.session_state.account_edit_loaded_id = None
            set_flash("success", "Account updated successfully.")
            st.rerun()


@st.dialog("Archive Account", icon = ":material/archive:", width = "small")
def archive_account_dialog(account_id):
    account = get_account_by_id(account_id)
    balance_row = get_balance_row(account_id)

    if account is None or balance_row is None:
        st.error("Unable to load the selected account.")
        return

    st.warning(
        "Archived accounts are hidden from new transactions, but their history "
        "and balance remain in Total Balance."
    )

    st.markdown(
        f"""
        - **Account:** {account['account_name']}
        - **Current Balance:** {format_currency(balance_row['current_balance'])}
        - **Transactions:** {balance_row['transaction_count']}
        """
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Yes, archive", type = "primary", key = "confirm_archive_account"):
            try:
                archive_account(account_id)
            except AccountError as error:
                st.error(str(error))
            else:
                set_flash("success", f"Account '{account['account_name']}' archived.")
                st.rerun()

    with col2:
        if st.button("No, cancel", key = "cancel_archive_account"):
            st.rerun()


@st.dialog("Restore Account", icon = ":material/restore:", width = "small")
def restore_account_dialog(account_id):
    account = get_account_by_id(account_id)
    balance_row = get_balance_row(account_id)

    if account is None or balance_row is None:
        st.error("Unable to load the selected account.")
        return

    st.info(
        "Restoring this account makes it available for new transactions again."
    )

    st.markdown(
        f"""
        - **Account:** {account['account_name']}
        - **Type:** {account['account_type']}
        - **Opening Balance:** {format_currency(account['opening_balance'])}
        - **Current Balance:** {format_currency(balance_row['current_balance'])}
        """
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Yes, restore", type = "primary", key = "confirm_restore_account"):
            try:
                restore_account(account_id)
            except AccountError as error:
                st.error(str(error))
                st.caption(
                    "Use Edit to rename this archived account, or use Merge & "
                    "Delete to move its transactions into the existing account."
                )
            else:
                set_flash("success", f"Account '{account['account_name']}' restored.")
                st.rerun()

    with col2:
        if st.button("No, cancel", key = "cancel_restore_account"):
            st.rerun()


@st.dialog("Delete Account", icon = ":material/delete:", width = "large")
def delete_account_dialog(account_id):
    account = get_account_by_id(account_id)
    balance_row = get_balance_row(account_id)
    balances = get_account_balances(include_inactive=True) or []

    if account is None or balance_row is None:
        st.error("Unable to load the selected account.")
        return

    transaction_count = balance_row["transaction_count"]
    opening_balance = account["opening_balance"]
    requires_transfer = transaction_count > 0 or opening_balance != 0

    if not requires_transfer:
        st.warning("Are you sure you want to permanently delete this account?")

        st.markdown(
            f"""
            - **Account:** {account['account_name']}
            - **Transactions:** 0
            - **Opening Balance:** {format_currency(opening_balance)}
            """
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button("Yes, delete", type = "primary", key = "confirm_delete_account"):
                try:
                    delete_account(account_id)
                except AccountError as error:
                    st.error(str(error))
                else:
                    set_flash("success", f"Account '{account['account_name']}' deleted.")
                    st.rerun()

        with col2:
            if st.button("No, cancel", key = "cancel_delete_account"):
                st.rerun()

        return

    st.warning(
        "This account has transactions or a non-zero Opening Balance. "
        "Choose another active account to receive them before deletion."
    )

    st.markdown(
        f"""
        - **Account:** {account['account_name']}
        - **Transactions to move:** {transaction_count}
        - **Opening Balance to merge:** {format_currency(opening_balance)}
        - **Current Balance:** {format_currency(balance_row['current_balance'])}
        """
    )

    target_options = [
        row for row in balances
        if row["is_active"] and row["account_id"] != account_id
    ]

    if not target_options:
        st.error(
            "No other active account is available. Create or restore another "
            "account before merging this one."
        )
        if st.button("Close", key = "close_delete_account"):
            st.rerun()
        return

    target_names = {
        row["account_id"]: row["account_name"]
        for row in target_options
    }
    target_account_id = st.selectbox(
        "Move transactions and Opening Balance to",
        options = [row["account_id"] for row in target_options],
        format_func = lambda value: target_names.get(value, str(value)),
        key = "account_delete_target",
    )

    st.caption(
        "All transactions will be reassigned, Opening Balance will be merged, "
        "and Total Balance will remain unchanged."
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Merge & Delete",
            type = "primary",
            key = "confirm_merge_delete_account",
        ):
            try:
                result = delete_account(account_id, target_account_id)
            except AccountError as error:
                st.error(str(error))
            else:
                set_flash(
                    "success",
                    f"Account '{account['account_name']}' merged into "
                    f"'{target_names[target_account_id]}' and deleted. "
                    f"Moved {result['moved_transaction_count']} transaction(s).",
                )
                st.rerun()

    with col2:
        if st.button("No, cancel", key = "cancel_merge_delete_account"):
            st.rerun()


def build_account_df(balances):
    rows = []

    for row in balances:
        rows.append({
            "Account": row["account_name"],
            "Type": row["account_type"],
            "Opening Balance": float(row["opening_balance"]),
            "Transactions": int(row["transaction_count"]),
            "Income": float(row["total_income"]),
            "Expense": float(row["total_expense"]),
            "Current Balance": float(row["current_balance"]),
        })

    return pd.DataFrame(rows)


def render_account_table(balances, archived=False):
    if not balances:
        st.markdown(
            '<div class="ft-empty-state">'
            + ("No archived accounts." if archived else "No active accounts yet.")
            + '</div>',
            unsafe_allow_html = True,
        )
        return

    df = build_account_df(balances)
    actions = (
        [":material/edit: Edit", ":material/restore: Restore", ":material/delete: Delete"]
        if archived
        else [":material/edit: Edit", ":material/archive: Archive", ":material/delete: Delete"]
    )
    df["Actions"] = [actions for _ in range(len(df))]

    click_key = "archived_account_action" if archived else "active_account_action"

    with st.container(
        border = True,
        key = "card_archived_accounts" if archived else "card_active_accounts",
    ):
        st.dataframe(
            df,
            column_config = {
                "Opening Balance": st.column_config.NumberColumn(
                    "Opening Balance (RM)",
                    format = "RM %.2f",
                ),
                "Income": st.column_config.NumberColumn(
                    "Income (RM)",
                    format = "RM %.2f",
                ),
                "Expense": st.column_config.NumberColumn(
                    "Expense (RM)",
                    format = "RM %.2f",
                ),
                "Current Balance": st.column_config.NumberColumn(
                    "Current Balance (RM)",
                    format = "RM %.2f",
                ),
                "Transactions": st.column_config.NumberColumn(
                    "Transactions",
                    format = "%d",
                ),
                "Actions": st.column_config.ButtonColumn(
                    "",
                    width = "medium",
                    alignment = "center",
                    type = "tertiary",
                    on_click = (
                        handle_archived_account_action
                        if archived
                        else handle_active_account_action
                    ),
                    key = click_key,
                ),
            },
            width = "stretch",
            hide_index = True,
        )


def handle_active_account_action():
    click = st.session_state.get("active_account_action")

    if click is None:
        return

    row_index = click["row"]
    label = click["label"]
    account_id = active_balances[row_index]["account_id"]

    if "Edit" in label:
        edit_account_dialog(account_id)
    elif "Archive" in label:
        archive_account_dialog(account_id)
    elif "Delete" in label:
        delete_account_dialog(account_id)


def handle_archived_account_action():
    click = st.session_state.get("archived_account_action")

    if click is None:
        return

    row_index = click["row"]
    label = click["label"]
    account_id = archived_balances[row_index]["account_id"]

    if "Edit" in label:
        edit_account_dialog(account_id)
    elif "Restore" in label:
        restore_account_dialog(account_id)
    elif "Delete" in label:
        delete_account_dialog(account_id)


def accounts_page():
    page_header(
        "Accounts",
        "account_balance_wallet",
        "Manage cash, bank and e-wallet accounts and their opening balances.",
    )

    show_flash()

    global active_balances, archived_balances

    balances = get_account_balances(include_inactive=True)

    if balances is None:
        st.error("Failed to retrieve accounts.")
        return

    active_balances = [row for row in balances if row["is_active"]]
    archived_balances = [row for row in balances if not row["is_active"]]
    total_balance = sum(
        (row["current_balance"] for row in balances),
        0,
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        metric_card(
            "Total Balance",
            format_currency(total_balance),
            variant = "balance",
            icon = "account_balance_wallet",
            card_key = "accounts_total",
            delta_text = "Includes archived accounts",
            delta_direction = "neutral",
            delta_icon = "",
        )

    with col2:
        metric_card(
            "Active Accounts",
            str(len(active_balances)),
            variant = "income",
            icon = "account_balance",
            card_key = "accounts_active",
            delta_text = "Available for new transactions",
            delta_direction = "neutral",
            delta_icon = "",
        )

    with col3:
        metric_card(
            "Archived Accounts",
            str(len(archived_balances)),
            variant = "savings",
            icon = "archive",
            card_key = "accounts_archived",
            delta_text = "History preserved",
            delta_direction = "neutral",
            delta_icon = "",
        )

    with st.container(border = True, key = "card_add_account"):
        section_header(
            "Add Account",
            icon = "add_card",
            subtitle = "Opening Balance is not recorded as Income.",
        )

        with st.form("add_account_form", clear_on_submit = True):
            col1, col2, col3 = st.columns([1.4, 1, 1])

            with col1:
                new_name = st.text_input(
                    "Account Name",
                    placeholder = "e.g. CIMB, Cash, Touch 'n Go",
                    key = "new_account_name",
                )

            with col2:
                new_type = st.selectbox(
                    "Account Type",
                    ACCOUNT_TYPES,
                    key = "new_account_type",
                )

            with col3:
                new_opening = st.number_input(
                    "Opening Balance (RM)",
                    min_value = -9999999999.99,
                    max_value = 9999999999.99,
                    value = 0.00,
                    step = 0.01,
                    format = "%.2f",
                    key = "new_account_opening",
                )

            submitted = st.form_submit_button(
                "Add Account",
                type = "primary",
            )

        if submitted:
            try:
                account = create_account(new_name, new_opening, new_type)
            except AccountError as error:
                st.error(str(error))
            else:
                set_flash(
                    "success",
                    f"Account '{account['account_name']}' created.",
                )
                st.rerun()

    section_header(
        "Active Accounts",
        icon = "account_balance",
        subtitle = "Available for new Income and Expense transactions",
    )
    render_account_table(active_balances, archived = False)

    with st.expander(
        f"Archived Accounts ({len(archived_balances)})",
        expanded = bool(archived_balances),
    ):
        st.caption(
            "Archived accounts keep their history and remain included in "
            "Total Balance. Restore them or merge them into an active account."
        )
        render_account_table(archived_balances, archived = True)


accounts_page()
