import logging
from urllib.parse import urlparse
from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from . import auth_bp
from .forms import LoginForm, RegisterForm
from ..extensions import db, oauth, limiter
from ..models.user import User
from ..models.category import Category
from ..models.tag import Tag

logger = logging.getLogger(__name__)


def _is_safe_redirect_url(target):
    """Allow only relative same-origin redirect paths."""
    if not target or not isinstance(target, str):
        return False
    cleaned = target.strip()
    if "\\" in cleaned or cleaned.startswith("//"):
        return False
    parsed = urlparse(cleaned)
    return not parsed.scheme and not parsed.netloc and parsed.path.startswith("/")


def _seed_defaults_for_user(user):
    """Create default account, categories and tags for a new user."""
    from ..models.account import Account

    default_account = Account(
        user_id=user.user_id,
        account_name="Primary Checking",
        account_type="bank",
        currency=user.preferred_currency or "PKR",
        is_active=True,
    )
    db.session.add(default_account)

    default_categories = [
        ("Salary", "income", "💰"),
        ("Freelance", "income", "💻"),
        ("Food", "expense", "🍔"),
        ("Transport", "expense", "🚗"),
        ("Utilities", "expense", "💡"),
        ("Entertainment", "expense", "🎬"),
        ("Health", "expense", "🏥"),
        ("Rent", "expense", "🏠"),
        ("Shopping", "expense", "🛍️"),
        ("Education", "expense", "📚"),
    ]
    for name, cat_type, icon in default_categories:
        cat = Category(
            user_id=user.user_id, name=name, type=cat_type, icon=icon, is_default=True
        )
        db.session.add(cat)

    default_tags = [
        ("essential", "#10b981"),
        ("leisure", "#f59e0b"),
        ("recurring", "#6366f1"),
        ("one-time", "#22d3ee"),
    ]
    for name, color in default_tags:
        tag = Tag(user_id=user.user_id, name=name, color=color)
        db.session.add(tag)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = (form.email.data or "").strip().lower()
        password = form.password.data or ""
        user = User.query.filter(db.func.lower(User.email) == email).first()
        if user and (
            user.check_password(password) or user.check_password(password.strip())
        ):
            remember = form.remember.data if hasattr(form, "remember") else True
            login_user(user, remember=remember)
            next_page = request.args.get("next")
            target = (
                next_page
                if _is_safe_redirect_url(next_page)
                else url_for("dashboard.index")
            )
            flash(f"Welcome back, {user.display_name}!", "success")
            return redirect(target)
        flash(
            "Invalid email or password. Please check your credentials or use the demo account below.",
            "danger",
        )

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = (form.email.data or "").strip().lower()
        existing = User.query.filter(db.func.lower(User.email) == email).first()
        if existing:
            flash("An account with this email already exists.", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            name=form.name.data.strip(),
            email=email,
            phone=form.phone.data.strip() if form.phone.data else None,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # Get user_id before seeding defaults

        _seed_defaults_for_user(user)
        db.session.commit()

        login_user(user, remember=True)
        flash("Account created successfully!", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login/google")
@limiter.limit("20 per minute")
def google_login():
    mode = request.args.get("mode", "login")
    fallback_endpoint = "auth.register" if mode == "register" else "auth.login"
    try:
        google = oauth.create_client("google")
        if google is None:
            flash(
                "Google OAuth is not configured yet. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env, or use email instead.",
                "warning",
            )
            return redirect(url_for(fallback_endpoint))
        redirect_uri = url_for("auth.google_callback", _external=True)
        return google.authorize_redirect(redirect_uri)
    except Exception:
        flash(
            "Google OAuth is not configured yet. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env, or use email instead.",
            "warning",
        )
        return redirect(url_for(fallback_endpoint))


@auth_bp.route("/callback")
def google_callback():
    try:
        google = oauth.create_client("google")
        if google is None:
            flash("Google OAuth is not configured.", "warning")
            return redirect(url_for("auth.login"))

        token = google.authorize_access_token()
        user_info = token.get("userinfo")
        if not user_info:
            user_info = google.userinfo()

        email = (user_info.get("email") or "").strip().lower() if user_info else ""
        google_sub = user_info.get("sub") if user_info else None
        if not email or not google_sub:
            flash("Google sign-in failed: incomplete profile information.", "danger")
            return redirect(url_for("auth.login"))

        # Check if user already exists (by google_id or case-insensitive email)
        user = User.query.filter_by(google_id=google_sub).first()
        if not user:
            user = User.query.filter(db.func.lower(User.email) == email).first()
            if user:
                # Link Google to existing account
                user.google_id = google_sub
                if not user.avatar_url and user_info.get("picture"):
                    user.avatar_url = user_info.get("picture")
            else:
                # Create new user from Google profile
                user = User(
                    name=(user_info.get("name") or email.split("@")[0]).strip(),
                    email=email,
                    google_id=google_sub,
                    avatar_url=user_info.get("picture"),
                )
                db.session.add(user)
                db.session.flush()
                _seed_defaults_for_user(user)

        db.session.commit()
        login_user(user, remember=True)
        flash(f"Welcome, {user.display_name}! Signed in with Google.", "success")
        return redirect(url_for("dashboard.index"))

    except Exception:
        db.session.rollback()
        logger.exception("Google OAuth sign-in failed")
        flash(
            "Google sign-in failed. Please try again or sign in with email.",
            "danger",
        )
        return redirect(url_for("auth.login"))


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
