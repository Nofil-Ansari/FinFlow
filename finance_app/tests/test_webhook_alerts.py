"""
tests/test_webhook_alerts.py — Comprehensive Tests for SMS & WhatsApp Webhook Alert Dispatchers
"""

import json
import unittest
from datetime import date
from unittest.mock import patch, MagicMock
from app import create_app, db
from app.models.user import User
from app.models.account import Account
from app.models.category import Category
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.webhook_config import WebhookConfig
from app.models.notification import Notification
from app.services.webhook_dispatcher import (
    generate_hmac_signature,
    format_alert_message,
    build_channel_payload,
    send_webhook_request,
    dispatch_budget_alert,
    test_webhook_connection,
)
from app.services.budget import check_and_alert


class WebhookAlertsTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        self.user = User(
            name="Test Alert User",
            email="alert_user@example.com",
            phone="+923001234567",
        )
        self.user.set_password("password123")
        db.session.add(self.user)
        db.session.commit()

        self.account = Account(
            user_id=self.user.user_id,
            account_name="Primary Checking",
            account_type="bank",
            currency="PKR",
        )
        self.category = Category(
            user_id=self.user.user_id,
            name="Groceries & Food",
            icon="🛒",
            type="expense",
        )
        db.session.add_all([self.account, self.category])
        db.session.commit()

        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.app_context.pop()

    def login(self):
        return self.client.post(
            "/auth/login",
            data={"email": "alert_user@example.com", "password": "password123"},
            follow_redirects=True,
        )

    # ── Unit Tests: HMAC Signature & Formatters ──────────────────────────────

    def test_generate_hmac_signature(self):
        """Verify HMAC-SHA256 signature generation."""
        payload = b'{"event":"test"}'
        secret = "super_secret_token_123"
        sig = generate_hmac_signature(payload, secret)

        self.assertTrue(sig.startswith("sha256="))
        self.assertEqual(len(sig), 7 + 64)  # 'sha256=' + 64 hex characters

        # Empty secret returns empty string
        self.assertEqual(generate_hmac_signature(payload, ""), "")
        self.assertEqual(generate_hmac_signature(payload, None), "")

    def test_format_alert_message(self):
        """Verify message formatting for warning and exceeded threshold levels."""
        msg_warn = format_alert_message(
            category_name="Groceries",
            spent=8000.0,
            limit=10000.0,
            percentage=80.0,
            alert_level="warning",
            currency="PKR",
        )
        self.assertIn("Budget Alert", msg_warn)
        self.assertIn("80%", msg_warn)
        self.assertIn("Groceries", msg_warn)

        msg_exceed = format_alert_message(
            category_name="Groceries",
            spent=12000.0,
            limit=10000.0,
            percentage=120.0,
            alert_level="exceeded",
            currency="PKR",
        )
        self.assertIn("Budget Exceeded", msg_exceed)
        self.assertIn("120%", msg_exceed)
        self.assertIn("2,000", msg_exceed)  # over by 2,000

    def test_build_channel_payload_whatsapp(self):
        """Verify WhatsApp payload contains target phone number, body, and type."""
        alert_data = {
            "level": "warning",
            "category": "Dining",
            "spent": 8500.0,
            "limit": 10000.0,
            "percentage": 85.0,
            "currency": "PKR",
            "message": "Warning alert text",
            "user": {"phone": "+923009999999"},
        }
        payload = build_channel_payload(
            "whatsapp", alert_data, phone_number="+923001111111"
        )
        self.assertEqual(payload["type"], "whatsapp")
        self.assertEqual(payload["to"], "+923001111111")
        self.assertEqual(payload["body"], "Warning alert text")
        self.assertEqual(payload["category"], "Dining")

    def test_build_channel_payload_sms(self):
        """Verify SMS payload format."""
        alert_data = {
            "level": "exceeded",
            "category": "Electronics",
            "spent": 25000.0,
            "limit": 20000.0,
            "percentage": 125.0,
            "currency": "PKR",
            "message": "Exceeded alert text",
            "user": {"phone": "+923009999999"},
        }
        payload = build_channel_payload("sms", alert_data)
        self.assertEqual(payload["type"], "sms")
        self.assertEqual(payload["to"], "+923009999999")
        self.assertIn("FinanceFlow Alert", payload["message"])
        self.assertEqual(payload["level"], "exceeded")

    def test_build_channel_payload_slack_and_discord(self):
        """Verify Slack and Discord rich payload structures."""
        alert_data = {
            "level": "warning",
            "category": "Travel",
            "spent": 8000.0,
            "limit": 10000.0,
            "percentage": 80.0,
            "currency": "PKR",
            "message": "Trip alert",
        }
        slack_payload = build_channel_payload("slack", alert_data)
        self.assertIn("blocks", slack_payload)
        self.assertEqual(slack_payload["text"], "Trip alert")

        discord_payload = build_channel_payload("discord", alert_data)
        self.assertIn("embeds", discord_payload)
        self.assertEqual(
            discord_payload["embeds"][0]["title"], "FinanceFlow Budget Alert: Travel"
        )

    # ── Unit Tests: HTTP Webhook Request Delivery ────────────────────────────

    @patch(
        "app.services.webhook_dispatcher.socket.getaddrinfo",
        return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
    )
    @patch("app.services.webhook_dispatcher.get_http_session")
    def test_send_webhook_request_success_with_signature(
        self, mock_session_getter, _mock_dns
    ):
        """Verify successful HTTP delivery sends HMAC header and Bearer token."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = '{"status":"delivered"}'

        mock_session = MagicMock()
        mock_session.post.return_value = mock_response
        mock_session_getter.return_value = mock_session

        success, code, text = send_webhook_request(
            url="https://api.gateway.com/webhook",
            payload={"event": "budget_alert"},
            secret_token="my_hmac_secret",
        )

        self.assertTrue(success)
        self.assertEqual(code, 200)
        self.assertEqual(text, '{"status":"delivered"}')

        # Check call arguments
        call_kwargs = mock_session.post.call_args[1]
        headers = call_kwargs["headers"]
        self.assertIn("X-FinanceFlow-Signature", headers)
        self.assertTrue(headers["X-FinanceFlow-Signature"].startswith("sha256="))
        self.assertEqual(headers["Authorization"], "Bearer my_hmac_secret")

    @patch(
        "app.services.webhook_dispatcher.socket.getaddrinfo",
        return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
    )
    @patch("app.services.webhook_dispatcher.get_http_session")
    def test_send_webhook_request_failure_handling(
        self, mock_session_getter, _mock_dns
    ):
        """Verify error handling on non-2xx response or network exception."""
        # 1. 500 Server Error
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Gateway Error"
        mock_session = MagicMock()
        mock_session.post.return_value = mock_response
        mock_session_getter.return_value = mock_session

        success, code, text = send_webhook_request(
            "https://api.gateway.com/fail", {"event": "test"}
        )
        self.assertFalse(success)
        self.assertEqual(code, 500)

        # 2. Network Timeout Exception
        mock_session.post.side_effect = Exception("Read timeout after 10s")
        success, code, text = send_webhook_request(
            "https://api.gateway.com/timeout", {"event": "test"}
        )
        self.assertFalse(success)
        self.assertEqual(code, 0)
        self.assertIn("Connection error", text)

    # ── Integration Tests: check_and_alert & Dispatcher ──────────────────────

    @patch("app.services.webhook_dispatcher.send_webhook_request")
    def test_budget_warning_and_exceeded_dual_level_alerting(self, mock_send):
        """Verify 80% warning fires once, 100% exceeded fires once, and subsequent txns debounce."""
        mock_send.return_value = (True, 200, "OK")

        # 1. Create a budget of 10,000 PKR for this month
        month_start = date.today().replace(day=1)
        budget = Budget(
            user_id=self.user.user_id,
            category_id=self.category.category_id,
            monthly_limit=10000.0,
            month=month_start,
            alert_threshold=0.80,
        )
        # Create a WhatsApp WebhookConfig for user
        wh = WebhookConfig(
            user_id=self.user.user_id,
            name="Personal WhatsApp",
            channel_type="whatsapp",
            url="https://api.whatsapp-gateway.com/send",
            phone_number="+923001234567",
            alert_on_warning=True,
            alert_on_exceeded=True,
            is_active=True,
        )
        db.session.add_all([budget, wh])
        db.session.commit()

        # 2. Spend 5,000 PKR (50%) -> No alert
        txn1 = Transaction(
            user_id=self.user.user_id,
            account_id=self.account.account_id,
            category_id=self.category.category_id,
            amount=5000.0,
            transaction_type="expense",
            transaction_date=date.today(),
        )
        db.session.add(txn1)
        db.session.commit()

        res1 = check_and_alert(
            self.user.user_id, self.category.category_id, month_start
        )
        self.assertIsNone(res1)
        self.assertEqual(mock_send.call_count, 0)
        self.assertEqual(Notification.query.count(), 0)

        # 3. Spend another 3,500 PKR (total 8,500 / 85%) -> Warning alert fires
        txn2 = Transaction(
            user_id=self.user.user_id,
            account_id=self.account.account_id,
            category_id=self.category.category_id,
            amount=3500.0,
            transaction_type="expense",
            transaction_date=date.today(),
        )
        db.session.add(txn2)
        db.session.commit()

        res2 = check_and_alert(
            self.user.user_id, self.category.category_id, month_start
        )
        self.assertEqual(res2, "warning")
        self.assertEqual(mock_send.call_count, 1)
        self.assertEqual(Notification.query.count(), 1)
        self.assertTrue(budget.warning_alert_sent)
        self.assertFalse(budget.exceeded_alert_sent)

        # 4. Small additional expense 500 PKR (total 9,000 / 90%) -> Debounced, no duplicate warning
        txn3 = Transaction(
            user_id=self.user.user_id,
            account_id=self.account.account_id,
            category_id=self.category.category_id,
            amount=500.0,
            transaction_type="expense",
            transaction_date=date.today(),
        )
        db.session.add(txn3)
        db.session.commit()

        res3 = check_and_alert(
            self.user.user_id, self.category.category_id, month_start
        )
        self.assertIsNone(res3)
        self.assertEqual(mock_send.call_count, 1)  # Still 1, not called again

        # 5. Spend another 2,000 PKR (total 11,000 / 110%) -> Exceeded alert fires
        txn4 = Transaction(
            user_id=self.user.user_id,
            account_id=self.account.account_id,
            category_id=self.category.category_id,
            amount=2000.0,
            transaction_type="expense",
            transaction_date=date.today(),
        )
        db.session.add(txn4)
        db.session.commit()

        res4 = check_and_alert(
            self.user.user_id, self.category.category_id, month_start
        )
        self.assertEqual(res4, "exceeded")
        self.assertEqual(mock_send.call_count, 2)  # Fired exceeded webhook
        self.assertEqual(Notification.query.count(), 2)
        self.assertTrue(budget.exceeded_alert_sent)

        # 6. Further expense 1,000 PKR (total 12,000) -> Both sent, debounced completely
        txn5 = Transaction(
            user_id=self.user.user_id,
            account_id=self.account.account_id,
            category_id=self.category.category_id,
            amount=1000.0,
            transaction_type="expense",
            transaction_date=date.today(),
        )
        db.session.add(txn5)
        db.session.commit()

        res5 = check_and_alert(
            self.user.user_id, self.category.category_id, month_start
        )
        self.assertIsNone(res5)
        self.assertEqual(mock_send.call_count, 2)

    # ── UI Route Tests: Webhook Configuration & Management ────────────────────

    def test_webhooks_management_routes(self):
        """Verify Webhook UI CRUD, toggle, and test ping routes."""
        self.login()

        # 1. GET /budgets/webhooks
        res = self.client.get("/budgets/webhooks")
        self.assertEqual(res.status_code, 200)
        html = res.data.decode("utf-8")
        self.assertIn("SMS & WhatsApp Webhook Alerts", html)
        self.assertIn("Add New Notification Dispatcher", html)

        # 2. POST /budgets/webhooks (Create WhatsApp Webhook)
        res_post = self.client.post(
            "/budgets/webhooks",
            data={
                "name": "My WhatsApp Alert",
                "channel_type": "whatsapp",
                "url": "https://api.mygateway.com/wa",
                "phone_number": "+923001234567",
                "secret_token": "secret_abc",
                "alert_on_warning": "y",
                "alert_on_exceeded": "y",
            },
            follow_redirects=True,
        )
        self.assertEqual(res_post.status_code, 200)
        wh = WebhookConfig.query.filter_by(name="My WhatsApp Alert").first()
        self.assertIsNotNone(wh)
        self.assertEqual(wh.channel_type, "whatsapp")
        self.assertEqual(wh.phone_number, "+923001234567")
        self.assertTrue(wh.is_active)

        # 3. POST /budgets/webhooks/<id>/toggle (Pause webhook)
        res_toggle = self.client.post(
            f"/budgets/webhooks/{wh.id}/toggle",
            follow_redirects=True,
        )
        self.assertEqual(res_toggle.status_code, 200)
        db.session.refresh(wh)
        self.assertFalse(wh.is_active)

        # Toggle back to active
        self.client.post(f"/budgets/webhooks/{wh.id}/toggle", follow_redirects=True)
        db.session.refresh(wh)
        self.assertTrue(wh.is_active)

        # 4. POST /budgets/webhooks/<id>/test (Send test payload)
        with patch("app.services.webhook_dispatcher.send_webhook_request") as mock_send:
            mock_send.return_value = (True, 200, "Delivered")
            res_test = self.client.post(
                f"/budgets/webhooks/{wh.id}/test",
                follow_redirects=True,
            )
            self.assertEqual(res_test.status_code, 200)
            self.assertEqual(mock_send.call_count, 1)
            db.session.refresh(wh)
            self.assertEqual(wh.last_status_code, 200)
            self.assertIsNotNone(wh.last_dispatched_at)

        # 5. POST /budgets/webhooks/<id>/delete (Delete webhook)
        res_del = self.client.post(
            f"/budgets/webhooks/{wh.id}/delete",
            follow_redirects=True,
        )
        self.assertEqual(res_del.status_code, 200)
        self.assertIsNone(db.session.get(WebhookConfig, wh.id))

    def test_webhook_ssrf_targets_blocked(self):
        """SSRF guardrails must block loopback, RFC1918, metadata IPs, and non-HTTP schemes."""
        blocked_urls = [
            "http://127.0.0.1:5000/api/v1/accounts",
            "http://localhost:5000/admin",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.1/internal",
            "http://192.168.1.1/router",
            "http://[::1]:5000/",
            "file:///etc/passwd",
            "https://user:pass@api.gateway.com/hook",
        ]
        for bad_url in blocked_urls:
            ok, code, _msg = send_webhook_request(bad_url, {"event": "test"})
            self.assertFalse(ok, f"Expected {bad_url} to be blocked")
            self.assertEqual(code, 0)

        # Form validation must also reject internal targets before DB persistence
        self.login()
        for bad_url in [
            "http://127.0.0.1:5000/hook",
            "http://169.254.169.254/latest/meta-data/",
            "file:///etc/passwd",
        ]:
            res = self.client.post(
                "/budgets/webhooks",
                data={
                    "name": "Bad SSRF Hook",
                    "channel_type": "generic",
                    "url": bad_url,
                },
                follow_redirects=True,
            )
            self.assertEqual(res.status_code, 200)
            self.assertIsNone(
                WebhookConfig.query.filter_by(url=bad_url).first(),
                f"Blocked URL {bad_url} should not be saved",
            )

    @patch(
        "app.services.webhook_dispatcher.socket.getaddrinfo",
        return_value=[(2, 1, 6, "", ("127.0.0.1", 443))],
    )
    @patch("app.services.webhook_dispatcher.get_http_session")
    def test_webhook_blocks_dns_resolving_to_private_ip(
        self, mock_session_getter, _mock_dns
    ):
        """Hostnames that resolve to loopback/private IPs must be rejected before POST."""
        ok, code, msg = send_webhook_request(
            "https://rebind.attacker.example/hook", {"event": "test"}
        )
        self.assertFalse(ok)
        self.assertEqual(code, 0)
        self.assertIn("internal IP", msg)
        mock_session_getter.return_value.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
