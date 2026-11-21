import logging
from abc import ABC, abstractmethod
from email.message import EmailMessage

import aiosmtplib

from app.config.settings import Settings

logger = logging.getLogger("uvicorn.error.email")


class EmailService(ABC):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    async def send(self, title: str, message: str, recipient: str) -> None: ...


class LoggingEmailService(EmailService):
    async def send(self, title: str, message: str, recipient: str) -> None:
        logger.info(
            "Email from %s to %s\nSubject: %s\n%s",
            self.settings.SMTP_USER,
            recipient,
            title,
            message,
        )


class SMTPEmailService(EmailService):
    async def send(self, title: str, message: str, recipient: str) -> None:
        email = EmailMessage()
        email["From"] = self.settings.SMTP_USER
        email["To"] = recipient
        email["Subject"] = title
        email.set_content(message)

        await aiosmtplib.send(
            email,
            hostname=self.settings.SMTP_HOST,
            port=self.settings.SMTP_PORT,
            username=self.settings.SMTP_USER,
            password=self.settings.SMTP_PASSWORD,
            use_tls=self.settings.SMTP_USE_TLS,
            start_tls=not self.settings.SMTP_USE_TLS,
            timeout=10,
        )
