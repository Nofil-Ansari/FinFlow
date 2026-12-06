from flask_wtf import FlaskForm
from wtforms import (
    SelectField,
    DecimalField,
    DateField,
    StringField,
    BooleanField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    NumberRange,
    Length,
    Optional,
    ValidationError,
)
from ..services.webhook_dispatcher import validate_webhook_url


class BudgetForm(FlaskForm):
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    monthly_limit = DecimalField(
        "Monthly Limit", validators=[DataRequired(), NumberRange(min=1)]
    )
    month = DateField("Month", validators=[DataRequired()])
    submit = SubmitField("Save Budget")


class WebhookConfigForm(FlaskForm):
    name = StringField(
        "Webhook Name",
        validators=[DataRequired(), Length(max=100)],
        render_kw={"placeholder": "e.g. My WhatsApp Gateway, Twilio SMS, Slack Alerts"},
    )
    channel_type = SelectField(
        "Notification Channel",
        choices=[
            ("whatsapp", "📱 WhatsApp (Business API / Twilio WhatsApp)"),
            ("sms", "💬 SMS Gateway (Twilio / HTTP SMS Gateway)"),
            ("generic", "🔗 Generic Webhook (Zapier / n8n / Custom Receiver)"),
            ("slack", "💼 Slack Incoming Webhook"),
            ("discord", "🎮 Discord Webhook"),
        ],
        default="whatsapp",
        validators=[DataRequired()],
    )
    url = StringField(
        "Webhook Destination URL",
        validators=[DataRequired(), Length(max=500)],
        render_kw={
            "placeholder": "https://api.your-gateway.com/webhook or https://hooks.slack.com/..."
        },
    )
    phone_number = StringField(
        "Recipient Phone Number (Optional)",
        validators=[Optional(), Length(max=30)],
        render_kw={"placeholder": "+923001234567"},
    )
    secret_token = StringField(
        "Secret Token / Bearer Key (Optional)",
        validators=[Optional(), Length(max=255)],
        render_kw={"placeholder": "Optional secret for HMAC signature or Bearer auth"},
    )
    alert_on_warning = BooleanField(
        "Dispatch on 80% Warning Threshold",
        default=True,
    )
    alert_on_exceeded = BooleanField(
        "Dispatch on 100% Exceeded Threshold",
        default=True,
    )
    submit = SubmitField("Save Webhook Dispatcher")

    def validate_url(self, field):
        is_valid, reason = validate_webhook_url(field.data, require_dns=False)
        if not is_valid:
            raise ValidationError(reason)
