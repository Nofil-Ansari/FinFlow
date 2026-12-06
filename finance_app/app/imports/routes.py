import os
import json
import uuid
from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request,
    session,
    current_app,
)
from flask_login import login_required, current_user
from . import imports_bp
from .parser import parse_csv, clean_data
from ..extensions import db
from ..models.transaction import Transaction
from ..models.account import Account
from ..models.category import Category
from ..services.auto_categorizer import auto_categorize
from ..services.budget import check_and_alert


def _get_import_storage_path(import_id: str) -> str:
    """Return isolated server-side JSON path for temporary import storage."""
    folder = os.path.join(current_app.config.get("UPLOAD_FOLDER", "uploads"), "imports")
    os.makedirs(folder, exist_ok=True)
    safe_id = "".join(c for c in import_id if c.isalnum() or c in "-_")
    return os.path.join(folder, f"{safe_id}.json")


def _save_import_rows(import_id: str, rows: list) -> None:
    """Persist parsed CSV rows server-side instead of bloating session cookies."""
    path = _get_import_storage_path(import_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f)


def _load_import_rows(import_id: str) -> list:
    """Retrieve temporary parsed rows by import_id."""
    if not import_id:
        return []
    path = _get_import_storage_path(import_id)
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _cleanup_import(import_id: str) -> None:
    """Delete server-side temporary file."""
    if not import_id:
        return
    path = _get_import_storage_path(import_id)
    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass


@imports_bp.route("/", methods=["GET", "POST"])
@login_required
def upload():
    accounts = Account.query.filter_by(
        user_id=current_user.user_id, is_deleted=False, is_active=True
    ).all()

    if request.method == "POST":
        file = request.files.get("csv_file")
        account_id = request.form.get("account_id", type=int)

        if not file or not file.filename or not file.filename.lower().endswith(".csv"):
            flash("Please upload a valid CSV file.", "danger")
            return render_template("imports/upload.html", accounts=accounts)

        account = (
            Account.query.filter_by(
                account_id=account_id,
                user_id=current_user.user_id,
                is_deleted=False,
                is_active=True,
            ).first()
            if account_id
            else None
        )
        if not account:
            flash("Please select a valid account.", "danger")
            return render_template("imports/upload.html", accounts=accounts)

        content = file.read()
        headers, rows = parse_csv(content)

        if not rows:
            flash("CSV file is empty.", "danger")
            return render_template("imports/upload.html", accounts=accounts)

        # Clean up any previous pending import for this session
        old_import_id = session.get("import_id")
        if old_import_id:
            _cleanup_import(old_import_id)

        # Store rows on server to prevent session cookie overflow (BUG-007)
        import_id = str(uuid.uuid4())
        _save_import_rows(import_id, rows)

        session["import_id"] = import_id
        session["import_headers"] = headers
        session["import_account_id"] = account_id

        return render_template(
            "imports/preview.html",
            headers=headers,
            rows=rows[:20],
            total_rows=len(rows),
            account_id=account_id,
        )

    return render_template("imports/upload.html", accounts=accounts)


@imports_bp.route("/confirm", methods=["POST"])
@login_required
def confirm():
    """Process mapped and cleaned data into transactions."""
    import_id = session.get("import_id")
    rows = _load_import_rows(import_id)
    # Backward compatibility fallback
    if not rows:
        rows = session.get("import_all_rows", [])

    account_id = session.get("import_account_id")
    account = (
        Account.query.filter_by(
            account_id=account_id,
            user_id=current_user.user_id,
            is_deleted=False,
            is_active=True,
        ).first()
        if account_id
        else None
    )

    if not rows or not account:
        flash("No data to import or invalid account. Please upload again.", "danger")
        return redirect(url_for("imports.upload"))

    # Get column mapping from form
    column_mapping = {
        "date": request.form.get("col_date", type=int),
        "amount": request.form.get("col_amount", type=int),
        "type": request.form.get("col_type", type=int),
        "description": request.form.get("col_description", type=int),
    }

    cleaned, errors = clean_data(rows, column_mapping)

    if not cleaned:
        flash(f"No valid rows to import. Errors: {len(errors)}", "danger")
        return redirect(url_for("imports.upload"))

    # Build a category lookup for auto-categorization
    user_categories = {
        c.name: c.category_id
        for c in Category.query.filter(
            (Category.user_id == current_user.user_id) | (Category.is_default == True)
        ).all()
    }

    # Insert transactions with auto-categorization
    count = 0
    auto_categorized = 0
    for record in cleaned:
        category_id = None
        desc = record.get("description", "")

        # Try auto-categorization from description
        suggested_cat = auto_categorize(desc)
        if suggested_cat and suggested_cat in user_categories:
            category_id = user_categories[suggested_cat]
            auto_categorized += 1

        txn = Transaction(
            user_id=current_user.user_id,
            account_id=account_id,
            amount=record["amount"],
            transaction_type=record["type"],
            transaction_date=record["date"],
            description=record["description"],
            category_id=category_id,
        )
        db.session.add(txn)
        count += 1

    db.session.commit()

    # Trigger budget threshold & webhook alert checks for imported expense categories
    checked_categories = set()
    for record in cleaned:
        if record.get("type") == "expense":
            desc = record.get("description", "")
            suggested_cat = auto_categorize(desc)
            cat_id = user_categories.get(suggested_cat)
            if (
                cat_id
                and (cat_id, record["date"].month, record["date"].year)
                not in checked_categories
            ):
                checked_categories.add(
                    (cat_id, record["date"].month, record["date"].year)
                )
                try:
                    check_and_alert(current_user.user_id, cat_id, record["date"])
                except Exception:
                    pass

    # Clean up server-side import file and session state
    if import_id:
        _cleanup_import(import_id)

    session.pop("import_id", None)
    session.pop("import_headers", None)
    session.pop("import_rows", None)
    session.pop("import_all_rows", None)
    session.pop("import_account_id", None)

    msg = f"Successfully imported {count} transaction(s)."
    if auto_categorized:
        msg += f" Auto-categorized {auto_categorized} transaction(s) using AI."
    if errors:
        msg += f" Skipped {len(errors)} row(s) with errors."
    flash(msg, "success")
    return redirect(url_for("transactions.index"))
