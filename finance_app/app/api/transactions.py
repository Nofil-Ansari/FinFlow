from datetime import date as date_cls
from decimal import Decimal, InvalidOperation
from flask import jsonify, request
from flask_login import login_required, current_user
from . import api_bp
from ..extensions import db
from ..models.account import Account
from ..models.transaction import Transaction
from ..services.budget import check_and_alert


@api_bp.route("/transactions")
@login_required
def list_transactions():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)

    query = Transaction.query.filter_by(user_id=current_user.user_id, is_deleted=False)

    txn_type = request.args.get("type")
    if txn_type in ("income", "expense"):
        query = query.filter_by(transaction_type=txn_type)

    pagination = query.order_by(Transaction.transaction_date.desc()).paginate(
        page=page, per_page=min(per_page, 100), error_out=False
    )

    return jsonify(
        {
            "transactions": [
                {
                    "id": t.transaction_id,
                    "amount": str(t.amount),
                    "type": t.transaction_type,
                    "category_id": t.category_id,
                    "account_id": t.account_id,
                    "description": t.description,
                    "date": t.transaction_date.isoformat(),
                    "currency": t.currency,
                }
                for t in pagination.items
            ],
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
        }
    )


@api_bp.route("/transactions", methods=["POST"])
@login_required
def create_transaction():
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400

    required = ["account_id", "amount", "transaction_type", "transaction_date"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

    account = Account.query.filter_by(
        account_id=data["account_id"], user_id=current_user.user_id, is_deleted=False
    ).first()
    if not account:
        return jsonify({"error": "Account not found"}), 404

    if data["transaction_type"] not in ("income", "expense"):
        return jsonify({"error": "transaction_type must be 'income' or 'expense'"}), 400

    try:
        amount = Decimal(str(data["amount"]))
    except (InvalidOperation, TypeError, ValueError):
        return jsonify({"error": "Invalid amount"}), 400
    if amount <= 0:
        return jsonify({"error": "amount must be greater than 0"}), 400

    try:
        txn_date = date_cls.fromisoformat(data["transaction_date"])
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid transaction_date; expected YYYY-MM-DD"}), 400

    txn = Transaction(
        user_id=current_user.user_id,
        account_id=account.account_id,
        category_id=data.get("category_id"),
        amount=amount,
        transaction_type=data["transaction_type"],
        description=data.get("description", ""),
        transaction_date=txn_date,
        currency=data.get("currency", "PKR"),
    )
    db.session.add(txn)
    db.session.commit()

    if txn.transaction_type == "expense" and txn.category_id:
        check_and_alert(current_user.user_id, txn.category_id, txn.transaction_date)

    return jsonify({"id": txn.transaction_id, "message": "Created"}), 201


@api_bp.route("/transactions/<int:txn_id>", methods=["DELETE"])
@login_required
def delete_transaction(txn_id):
    txn = Transaction.query.filter_by(
        transaction_id=txn_id, user_id=current_user.user_id, is_deleted=False
    ).first()
    if not txn:
        return jsonify({"error": "Not found"}), 404

    txn.soft_delete()
    db.session.commit()
    return jsonify({"message": "Deleted"})
