from datetime import datetime
from ..extensions import db


class WebhookConfig(db.Model):
    """User-configured Webhook endpoint for SMS, WhatsApp, Slack, Discord, and generic budget alerts."""

    __tablename__ = "webhook_configs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id"), nullable=False, index=True
    )
    name = db.Column(db.String(100), nullable=False)
    channel_type = db.Column(
        db.String(20), nullable=False, default="generic"
    )  # 'whatsapp', 'sms', 'generic', 'slack', 'discord'
    url = db.Column(db.String(500), nullable=False)
    phone_number = db.Column(db.String(30), nullable=True)
    secret_token = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    alert_on_warning = db.Column(db.Boolean, default=True)
    alert_on_exceeded = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_dispatched_at = db.Column(db.DateTime, nullable=True)
    last_status_code = db.Column(db.Integer, nullable=True)
    last_error = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<WebhookConfig {self.id}: {self.name} ({self.channel_type})>"
