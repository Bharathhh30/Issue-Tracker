"""Email delivery service — password reset emails via SMTP or stdout log."""

import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib

from app.config import settings

logger = logging.getLogger(__name__)


async def send_password_reset_email(to_email: str, raw_token: str) -> None:
    """Send a password reset link to the user's email address.

    Behaviour is controlled by the EMAIL_PROVIDER setting:
    - ``none``  — logs the reset URL to stdout only (development default)
    - ``smtp``  — sends via STARTTLS SMTP using the configured credentials

    Failures are always caught and logged. The caller is never interrupted
    by a delivery failure — the endpoint should still return 202 regardless.

    Args:
        to_email: Recipient email address.
        raw_token: The plaintext password reset token (pre-hash, single-use).
    """
    reset_url = f"{settings.FRONTEND_URL}/auth/reset-password?token={raw_token}"

    if settings.EMAIL_PROVIDER == "none":
        logger.info(
            "Password reset link (EMAIL_PROVIDER=none): %s -> %s",
            to_email,
            reset_url,
        )
        return

    if settings.EMAIL_PROVIDER == "smtp":
        await _send_smtp(to_email, reset_url)
        return

    logger.warning(
        "Unknown EMAIL_PROVIDER=%r — email not sent.", settings.EMAIL_PROVIDER
    )


async def _send_smtp(to_email: str, reset_url: str) -> None:
    """Deliver the password reset email via STARTTLS SMTP.

    Silently logs any delivery error — never raises.
    """
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Reset your password"
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email

    text_body = (
        f"You requested a password reset.\n\n"
        f"Click the link below to set a new password (valid for 15 minutes):\n"
        f"{reset_url}\n\n"
        f"If you did not request this, you can safely ignore this email."
    )
    html_body = (
        f"<p>You requested a password reset.</p>"
        f"<p><a href='{reset_url}'>Reset your password</a> (valid for 15 minutes).</p>"
        f"<p>If you did not request this, you can safely ignore this email.</p>"
    )

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER or None,
            password=settings.SMTP_PASS or None,
            start_tls=True,
        )
        logger.info("Password reset email sent to %s", to_email)
    except Exception:
        logger.exception("Failed to send password reset email to %s", to_email)
