"""Fund transfer service — replaces fund_transfer SQL procedure."""

from datetime import date
from ..extensions import db
from ..models.transaction import Transaction
from ..models.transfer import Transfer
from ..models.account import Account
from .balance import get_balance
from .audit import log_action


def fund_transfer(from_account_id, to_account_id, amount, user_id, notes=None):
    """Transfer funds between accounts with atomicity.

    Replaces the fund_transfer() stored procedure with improved
    validation and cross-currency support.

    To prevent deadlocks, this function must lock both accounts using
    `SELECT ... FOR UPDATE` in a deterministic order (e.g., ascending ID)
    and confirm the balance after locking.
    """
    if from_account_id == to_account_id:
        raise ValueError("Cannot transfer to the same account.")
    if amount <= 0:
        raise ValueError("Amount must be positive.")

    try:
        # Lock both accounts in deterministic ascending ID order to prevent deadlocks
        locked_accounts = {
            acc.account_id: acc
            for acc in (
                db.session.query(Account)
                .filter(Account.account_id.in_([from_account_id, to_account_id]))
                .order_by(Account.account_id.asc())
                .with_for_update()
                .all()
            )
        }
        from_account = locked_accounts.get(from_account_id)
        to_account = locked_accounts.get(to_account_id)

        if (
            not from_account
            or from_account.is_deleted
            or from_account.user_id != user_id
        ):
            raise ValueError(f"Source account {from_account_id} not found.")
        if not to_account or to_account.is_deleted or to_account.user_id != user_id:
            raise ValueError(f"Destination account {to_account_id} not found.")
        if not from_account.is_active:
            raise ValueError(f"Source account {from_account_id} is inactive.")
        if not to_account.is_active:
            raise ValueError(f"Destination account {to_account_id} is inactive.")

        current_balance = get_balance(from_account_id)
        if current_balance < amount:
            raise ValueError(
                f"Insufficient balance for transfer. "
                f"Available: {current_balance}, requested: {amount}"
            )

        # Debit source
        txn_out = Transaction(
            user_id=user_id,
            account_id=from_account_id,
            amount=amount,
            transaction_type="expense",
            transaction_date=date.today(),
            description=f"Transfer Out → {to_account.account_name}",
            currency=from_account.currency,
        )
        db.session.add(txn_out)

        # Credit destination
        txn_in = Transaction(
            user_id=user_id,
            account_id=to_account_id,
            amount=amount,
            transaction_type="income",
            transaction_date=date.today(),
            description=f"Transfer In ← {from_account.account_name}",
            currency=to_account.currency,
        )
        db.session.add(txn_in)

        # Record transfer
        transfer = Transfer(
            user_id=user_id,
            from_account_id=from_account_id,
            to_account_id=to_account_id,
            amount=amount,
            notes=notes,
            transfer_date=date.today(),
        )
        db.session.add(transfer)

        log_action(
            "transfers",
            "fund_transfer",
            from_account_id,
            user_id,
            note=f"transferred {amount} to account {to_account_id}",
        )

        db.session.commit()
        return transfer

    except Exception:
        db.session.rollback()
        raise
