"""
services/webhook_dispatcher.py — Budget Alert Notification Dispatchers
────────────────────────────────────────────────────────────────────────
Dispatches real-time budget threshold warnings and overspend notifications
to external webhooks, SMS gateways, and WhatsApp endpoints with:
  - Channel-specific payload formatters (WhatsApp, SMS, Slack, Discord, Generic)
  - Resilient HTTP requests via connection pooling and exponential backoff
  - Optional HMAC-SHA256 signature verification headers (X-FinanceFlow-Signature)
  - Automatic credential sanitization in logging
  - Webhook delivery health and status tracking
"""

import hmac
import hashlib
import ipaddress
import json
import logging
import socket
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple, List
from urllib.parse import urlparse
from flask import current_app
from ..extensions import db
from ..models.webhook_config import WebhookConfig
from .http_client import get_http_session, sanitize_url

logger = logging.getLogger(__name__)

_BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


def _is_disallowed_ip(ip_str: str) -> bool:
    """Return True if the IP is private, loopback, link-local, multicast, reserved, or unspecified."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or not ip_obj.is_global
    )


def validate_webhook_url(url: str, require_dns: bool = True) -> Tuple[bool, str]:
    """Validate that a webhook URL is HTTP(S) and does not target internal/private networks."""
    if not url or not isinstance(url, str):
        return False, "Webhook destination URL is empty"

    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "Webhook URL must use http or https scheme"
    if parsed.username or parsed.password:
        return False, "Webhook URL must not contain embedded credentials"

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        return False, "Webhook URL must include a valid hostname"
    if (
        hostname in _BLOCKED_HOSTNAMES
        or hostname.endswith(".local")
        or hostname.endswith(".internal")
    ):
        return False, "Webhook target hostname is not permitted"

    # Reject literal private/loopback/link-local IPs immediately
    try:
        ipaddress.ip_address(hostname)
        if _is_disallowed_ip(hostname):
            return False, "Webhook target IP address is not permitted"
        return True, ""
    except ValueError:
        pass

    # Resolve hostname and reject if any returned IP is private/internal
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        if require_dns:
            return False, "Unable to resolve webhook hostname"
        return True, ""

    if not addr_info:
        return False, "Unable to resolve webhook hostname"

    for entry in addr_info:
        resolved_ip = entry[4][0]
        if _is_disallowed_ip(resolved_ip):
            return False, "Webhook target resolves to a disallowed internal IP address"

    return True, ""


def generate_hmac_signature(payload_bytes: bytes, secret: str) -> str:
    """Compute HMAC-SHA256 hex digest for webhook payload verification."""
    if not secret:
        return ""
    mac = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256)
    return f"sha256={mac.hexdigest()}"


def format_alert_message(
    category_name: str,
    spent: float,
    limit: float,
    percentage: float,
    alert_level: str,
    currency: str = "PKR",
) -> str:
    """Generate human-readable alert message adapted for chat/SMS channels."""
    if alert_level == "exceeded":
        over_by = spent - limit
        return (
            f"🚨 *FinanceFlow Budget Exceeded*: You have spent {spent:,.0f} {currency} "
            f"({percentage:.0f}%) of your {limit:,.0f} {currency} budget for *{category_name}*. "
            f"You are over budget by {over_by:,.0f} {currency}!"
        )
    else:
        remaining = max(0.0, limit - spent)
        return (
            f"⚠️ *FinanceFlow Budget Alert*: You have reached {percentage:.0f}% of your monthly "
            f"budget for *{category_name}* ({spent:,.0f} / {limit:,.0f} {currency}). "
            f"Remaining balance: {remaining:,.0f} {currency}."
        )


def build_channel_payload(
    channel_type: str,
    alert_data: Dict[str, Any],
    phone_number: Optional[str] = None,
) -> Dict[str, Any]:
    """Format payload dictionary according to the destination channel schema."""
    level = alert_data.get("level", "warning")
    category = alert_data.get("category", "General")
    spent = alert_data.get("spent", 0.0)
    limit = alert_data.get("limit", 0.0)
    pct = alert_data.get("percentage", 0.0)
    currency = alert_data.get("currency", "PKR")
    message = alert_data.get("message", "")
    timestamp = alert_data.get("timestamp", datetime.now(timezone.utc).isoformat())
    target_phone = phone_number or alert_data.get("user", {}).get("phone") or ""

    if channel_type == "whatsapp":
        return {
            "to": target_phone,
            "type": "whatsapp",
            "body": message,
            "event": "budget_alert",
            "level": level,
            "category": category,
            "spent": spent,
            "limit": limit,
            "percentage": pct,
            "currency": currency,
            "timestamp": timestamp,
        }

    elif channel_type == "sms":
        sms_body = (
            f"FinanceFlow Alert: Spent {spent:,.0f} {currency} ({pct:.0f}%) of {limit:,.0f} {currency} "
            f"budget for {category}. Level: {level.upper()}."
        )
        return {
            "to": target_phone,
            "type": "sms",
            "message": sms_body,
            "event": "budget_alert",
            "level": level,
            "category": category,
            "spent": spent,
            "limit": limit,
            "percentage": pct,
            "currency": currency,
            "timestamp": timestamp,
        }

    elif channel_type == "slack":
        return {
            "text": message,
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"Budget Alert: {category}",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Category:*\n{category}"},
                        {"type": "mrkdwn", "text": f"*Status:*\n{level.upper()}"},
                        {
                            "type": "mrkdwn",
                            "text": f"*Spent:*\n{spent:,.0f} {currency} ({pct:.0f}%)",
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Monthly Limit:*\n{limit:,.0f} {currency}",
                        },
                    ],
                },
            ],
        }

    elif channel_type == "discord":
        color = 15158332 if level == "exceeded" else 15844367
        return {
            "content": message,
            "embeds": [
                {
                    "title": f"FinanceFlow Budget Alert: {category}",
                    "description": message,
                    "color": color,
                    "fields": [
                        {
                            "name": "Spent",
                            "value": f"{spent:,.0f} {currency}",
                            "inline": True,
                        },
                        {
                            "name": "Limit",
                            "value": f"{limit:,.0f} {currency}",
                            "inline": True,
                        },
                        {"name": "Usage", "value": f"{pct:.1f}%", "inline": True},
                    ],
                    "timestamp": timestamp,
                }
            ],
        }

    # Default / Generic webhook payload
    return {
        "event": alert_data.get("event", "budget_alert"),
        "timestamp": timestamp,
        "level": level,
        "category": category,
        "spent": spent,
        "limit": limit,
        "remaining": max(0.0, limit - spent),
        "percentage": pct,
        "currency": currency,
        "message": message,
        "user": alert_data.get("user", {}),
    }


def send_webhook_request(
    url: str,
    payload: Dict[str, Any],
    secret_token: Optional[str] = None,
    timeout: float = 10.0,
) -> Tuple[bool, int, str]:
    """Execute resilient HTTP POST delivery to destination webhook URL."""
    if not url:
        return False, 0, "Webhook destination URL is empty"

    is_valid, err_reason = validate_webhook_url(url, require_dns=True)
    if not is_valid:
        logger.warning(f"Blocked unsafe webhook URL {sanitize_url(url)}: {err_reason}")
        return False, 0, err_reason

    payload_json = json.dumps(payload, default=str)
    payload_bytes = payload_json.encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "FinanceFlow-Alert-Dispatcher/1.0",
    }

    if secret_token and secret_token.strip():
        secret = secret_token.strip()
        headers["X-FinanceFlow-Signature"] = generate_hmac_signature(
            payload_bytes, secret
        )
        headers["Authorization"] = f"Bearer {secret}"

    session = get_http_session()
    safe_target = sanitize_url(url)

    try:
        response = session.post(
            url,
            data=payload_bytes,
            headers=headers,
            timeout=(3.05, timeout),
            allow_redirects=False,
        )
        status_code = response.status_code
        success = 200 <= status_code < 300
        resp_snippet = response.text[:200] if response.text else f"HTTP {status_code}"

        if success:
            logger.info(
                f"Webhook dispatched successfully to {safe_target} (HTTP {status_code})"
            )
        else:
            logger.warning(
                f"Webhook target {safe_target} returned non-2xx status: {status_code}"
            )

        return success, status_code, resp_snippet

    except Exception as exc:
        err_msg = str(exc)
        logger.error(f"Failed to dispatch webhook to {safe_target}: {err_msg}")
        return False, 0, f"Connection error: {err_msg[:200]}"


def dispatch_budget_alert(
    user,
    budget,
    category,
    spent: float,
    limit: float,
    percentage: float,
    alert_level: str,
) -> Dict[str, Any]:
    """Dispatch budget threshold alert to all active user webhooks & env endpoints."""
    currency = getattr(user, "preferred_currency", "PKR") or "PKR"
    cat_name = category.name if category else "General"
    timestamp = datetime.now(timezone.utc).isoformat()
    message = format_alert_message(
        cat_name, spent, limit, percentage, alert_level, currency
    )

    alert_data = {
        "event": "budget_alert",
        "level": alert_level,
        "category": cat_name,
        "spent": spent,
        "limit": limit,
        "percentage": percentage,
        "currency": currency,
        "message": message,
        "timestamp": timestamp,
        "user": {
            "user_id": user.user_id if user else None,
            "name": user.name if user else "",
            "email": user.email if user else "",
            "phone": user.phone if user else "",
        },
    }

    results: List[Dict[str, Any]] = []

    # 1. Dispatch to user-configured WebhookConfig records
    if user and hasattr(user, "user_id"):
        query = WebhookConfig.query.filter_by(user_id=user.user_id, is_active=True)
        if alert_level == "warning":
            query = query.filter_by(alert_on_warning=True)
        elif alert_level == "exceeded":
            query = query.filter_by(alert_on_exceeded=True)

        user_configs = query.all()
        for cfg in user_configs:
            payload = build_channel_payload(
                cfg.channel_type,
                alert_data,
                phone_number=cfg.phone_number,
            )
            success, code, resp = send_webhook_request(
                url=cfg.url,
                payload=payload,
                secret_token=cfg.secret_token,
            )
            # Record audit delivery metadata
            cfg.last_dispatched_at = datetime.now(timezone.utc)
            cfg.last_status_code = code
            cfg.last_error = "" if success else resp
            results.append(
                {
                    "source": "user_config",
                    "id": cfg.id,
                    "name": cfg.name,
                    "channel": cfg.channel_type,
                    "success": success,
                    "status_code": code,
                    "detail": resp,
                }
            )

        if user_configs:
            try:
                db.session.commit()
            except Exception as e:
                logger.error(f"Failed to persist webhook dispatch metadata: {e}")
                db.session.rollback()

    # 2. Check environment-level fallback webhooks if configured
    env_targets = [
        ("whatsapp", current_app.config.get("WHATSAPP_WEBHOOK_URL")),
        ("sms", current_app.config.get("SMS_WEBHOOK_URL")),
        ("generic", current_app.config.get("WEBHOOK_NOTIFICATION_URL")),
    ]

    for channel, env_url in env_targets:
        if env_url and env_url.strip():
            payload = build_channel_payload(
                channel, alert_data, phone_number=getattr(user, "phone", None)
            )
            success, code, resp = send_webhook_request(
                url=env_url.strip(), payload=payload
            )
            results.append(
                {
                    "source": f"env_{channel}",
                    "channel": channel,
                    "success": success,
                    "status_code": code,
                    "detail": resp,
                }
            )

    success_count = sum(1 for r in results if r["success"])
    failure_count = len(results) - success_count

    return {
        "dispatched_count": len(results),
        "success_count": success_count,
        "failure_count": failure_count,
        "alert_level": alert_level,
        "results": results,
    }


def test_webhook_connection(config: WebhookConfig) -> Tuple[bool, int, str]:
    """Send an immediate test alert to verify endpoint connectivity."""
    test_data = {
        "event": "test_notification",
        "level": "test",
        "category": "System Verification",
        "spent": 8500.0,
        "limit": 10000.0,
        "percentage": 85.0,
        "currency": "PKR",
        "message": (
            "✅ *FinanceFlow Webhook Verification*: Budget alert dispatcher successfully connected! "
            "You will receive live overspend alerts for your configured categories."
        ),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user": {
            "user_id": config.user_id,
            "name": config.user.name if config.user else "Account Owner",
            "phone": config.phone_number or (config.user.phone if config.user else ""),
        },
    }

    payload = build_channel_payload(
        config.channel_type,
        test_data,
        phone_number=config.phone_number,
    )

    success, code, resp = send_webhook_request(
        url=config.url,
        payload=payload,
        secret_token=config.secret_token,
    )

    config.last_dispatched_at = datetime.now(timezone.utc)
    config.last_status_code = code
    config.last_error = "" if success else resp

    try:
        db.session.commit()
    except Exception as e:
        logger.error(f"Failed to commit webhook test ping status: {e}")
        db.session.rollback()

    return success, code, resp
