from datetime import date
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from . import budgets_bp
from .forms import BudgetForm, WebhookConfigForm
from ..extensions import db
from ..models.budget import Budget
from ..models.category import Category
from ..models.webhook_config import WebhookConfig
from ..services.budget import get_budget_status
from ..services.webhook_dispatcher import test_webhook_connection


@budgets_bp.route("/")
@login_required
def index():
    month_start = date.today().replace(day=1)
    budget_status = get_budget_status(current_user.user_id, month_start)
    return render_template(
        "budgets/list.html", budget_status=budget_status, current_month=month_start
    )


@budgets_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = BudgetForm()
    categories = Category.query.filter(
        db.or_(Category.user_id == current_user.user_id, Category.user_id.is_(None)),
        Category.type == "expense",
    ).all()
    form.category_id.choices = [
        (c.category_id, f"{c.icon} {c.name}") for c in categories
    ]

    if form.validate_on_submit():
        budget = Budget(
            user_id=current_user.user_id,
            category_id=form.category_id.data,
            monthly_limit=form.monthly_limit.data,
            month=form.month.data.replace(day=1),
        )
        db.session.add(budget)
        db.session.commit()
        flash("Budget created!", "success")
        return redirect(url_for("budgets.index"))

    form.month.data = form.month.data or date.today().replace(day=1)
    return render_template("budgets/form.html", form=form, title="Add Budget")


@budgets_bp.route("/edit/<int:budget_id>", methods=["GET", "POST"])
@login_required
def edit(budget_id):
    budget = Budget.query.filter_by(
        budget_id=budget_id, user_id=current_user.user_id
    ).first_or_404()

    form = BudgetForm(obj=budget)
    categories = Category.query.filter(
        db.or_(Category.user_id == current_user.user_id, Category.user_id.is_(None)),
        Category.type == "expense",
    ).all()
    form.category_id.choices = [
        (c.category_id, f"{c.icon} {c.name}") for c in categories
    ]

    if form.validate_on_submit():
        budget.category_id = form.category_id.data
        budget.monthly_limit = form.monthly_limit.data
        budget.month = form.month.data.replace(day=1)
        budget.alert_sent = False  # Reset alert on limit change
        budget.warning_alert_sent = False
        budget.exceeded_alert_sent = False
        db.session.commit()
        flash("Budget updated!", "success")
        return redirect(url_for("budgets.index"))

    return render_template("budgets/form.html", form=form, title="Edit Budget")


@budgets_bp.route("/delete/<int:budget_id>", methods=["POST"])
@login_required
def delete(budget_id):
    budget = Budget.query.filter_by(
        budget_id=budget_id, user_id=current_user.user_id
    ).first_or_404()
    db.session.delete(budget)
    db.session.commit()
    flash("Budget deleted.", "info")
    return redirect(url_for("budgets.index"))


# ── Webhook Notification Dispatcher Routes ──────────────────────────────────


@budgets_bp.route("/webhooks", methods=["GET", "POST"])
@login_required
def webhooks():
    """List configured notification webhooks and handle new dispatcher setup."""
    form = WebhookConfigForm()

    if form.validate_on_submit():
        config = WebhookConfig(
            user_id=current_user.user_id,
            name=form.name.data.strip(),
            channel_type=form.channel_type.data,
            url=form.url.data.strip(),
            phone_number=(
                form.phone_number.data.strip() if form.phone_number.data else None
            ),
            secret_token=(
                form.secret_token.data.strip() if form.secret_token.data else None
            ),
            alert_on_warning=form.alert_on_warning.data,
            alert_on_exceeded=form.alert_on_exceeded.data,
            is_active=True,
        )
        db.session.add(config)
        db.session.commit()
        flash(f"Webhook dispatcher '{config.name}' created successfully!", "success")
        return redirect(url_for("budgets.webhooks"))

    user_webhooks = (
        WebhookConfig.query.filter_by(user_id=current_user.user_id)
        .order_by(WebhookConfig.created_at.desc())
        .all()
    )

    return render_template(
        "budgets/webhooks.html",
        form=form,
        webhooks=user_webhooks,
    )


@budgets_bp.route("/webhooks/<int:config_id>/toggle", methods=["POST"])
@login_required
def toggle_webhook(config_id):
    """Enable or disable an existing webhook dispatcher."""
    config = WebhookConfig.query.filter_by(
        id=config_id, user_id=current_user.user_id
    ).first_or_404()
    config.is_active = not config.is_active
    db.session.commit()
    status = "enabled" if config.is_active else "paused"
    flash(f"Webhook '{config.name}' is now {status}.", "info")
    return redirect(url_for("budgets.webhooks"))


@budgets_bp.route("/webhooks/<int:config_id>/test", methods=["POST"])
@login_required
def test_webhook(config_id):
    """Dispatch an immediate verification payload to test endpoint connectivity."""
    config = WebhookConfig.query.filter_by(
        id=config_id, user_id=current_user.user_id
    ).first_or_404()

    success, code, _msg = test_webhook_connection(config)
    if success:
        flash(
            f"✅ Test webhook sent successfully to '{config.name}'! (Status: {code})",
            "success",
        )
    else:
        flash(
            f"⚠️ Webhook test failed for '{config.name}'. HTTP Status: {code}",
            "danger",
        )

    return redirect(url_for("budgets.webhooks"))


@budgets_bp.route("/webhooks/<int:config_id>/delete", methods=["POST"])
@login_required
def delete_webhook(config_id):
    """Delete a configured webhook dispatcher."""
    config = WebhookConfig.query.filter_by(
        id=config_id, user_id=current_user.user_id
    ).first_or_404()
    name = config.name
    db.session.delete(config)
    db.session.commit()
    flash(f"Webhook dispatcher '{name}' deleted.", "info")
    return redirect(url_for("budgets.webhooks"))
