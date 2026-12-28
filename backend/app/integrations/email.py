"""Email sender boundary (SMTP via env; no hard-coded hosts/credentials)."""
from __future__ import annotations
import os
import smtplib
from email.message import EmailMessage

from ..core.errors import ConfigurationError


class EmailSender:
    def __init__(self, smtp_factory=None):
        self.smtp_factory = smtp_factory

    def send(self, to_ref: str, subject: str, body: str) -> dict:
        host = os.environ.get("SMTP_HOST", "")
        if not host and self.smtp_factory is None:
            raise ConfigurationError("Email is not configured (SMTP_HOST missing)")
        message = EmailMessage()
        message["To"] = to_ref
        message["Subject"] = subject
        message.set_content(body)
        if self.smtp_factory is not None:
            with self.smtp_factory() as smtp:
                smtp.send_message(message)
            return {"sent": True, "channel": "email", "recipient_ref": to_ref}
        port = int(os.environ.get("SMTP_PORT", "587"))
        user = os.environ.get("SMTP_USER", "")
        password = os.environ.get("SMTP_PASSWORD", "")
        with smtplib.SMTP(host, port, timeout=30) as smtp:
            if user:
                smtp.starttls()
                smtp.login(user, password)
            smtp.send_message(message)
        return {"sent": True, "channel": "email", "recipient_ref": to_ref}
