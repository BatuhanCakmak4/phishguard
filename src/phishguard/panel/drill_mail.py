"""What a drill needs from outside the panel: the mail server and DNS."""

from __future__ import annotations

import re
import smtplib
import ssl
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from email.message import EmailMessage
from urllib.parse import urlsplit

_DOMAIN = re.compile(r"(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]")
# Nobody can prove these through public DNS. A company's internal DNS could pretend to.
_PUBLIC_MAIL = re.compile(
    r"(?:gmail|googlemail|outlook|hotmail|live|msn|yahoo|ymail|icloud|me|mac|aol|proton|protonmail|pm|gmx|"
    r"yandex|mail|mynet|zoho|tutanota)\.(?:[a-z]{2,4})(?:\.[a-z]{2})?"
)


class ConfigError(ValueError):
    """A setting on the server is missing or wrong. The message is shown to the administrator."""


class MailError(Exception):
    """The mail server cannot be used at the moment. Nobody received anything because of it."""


class Refused(Exception):
    """The mail server did not take one message."""

    def __init__(self, reason: str, retry: bool = False, broken: bool = False) -> None:
        super().__init__(reason)
        self.retry = retry
        self.broken = broken  # the connection cannot be used for the next message


class DnsError(Exception):
    """DNS did not answer, so nothing is known about the domain."""


def clean_domain(text: str) -> str | None:
    """The domain in lower-case ASCII, or None when it cannot belong to a company."""
    try:
        domain = text.strip().rstrip(".").encode("idna").decode().lower()
    except UnicodeError:
        return None
    return domain if _DOMAIN.fullmatch(domain) and not _PUBLIC_MAIL.fullmatch(domain) else None


def txt_records(name: str) -> list[str]:
    import dns.exception
    import dns.resolver

    try:
        answer = dns.resolver.resolve(name, "TXT", lifetime=6)
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return []
    except dns.exception.DNSException as error:
        raise DnsError(str(error)) from error
    return [b"".join(record.strings).decode("ascii", "replace") for record in answer]


@dataclass(frozen=True)
class MailServer:
    """The company's own mail server."""

    host: str
    port: int
    security: str  # starttls, tls or none
    user: str = ""
    password: str = field(default="", repr=False)

    @contextmanager
    def session(self) -> Iterator[smtplib.SMTP]:
        try:
            if self.security == "tls":
                smtp = smtplib.SMTP_SSL(
                    self.host, self.port, timeout=20, context=ssl.create_default_context()
                )
            else:
                smtp = smtplib.SMTP(self.host, self.port, timeout=20)
        except (OSError, smtplib.SMTPException) as error:
            raise MailError(f"Posta sunucusuna bağlanılamadı ({type(error).__name__}).") from error
        try:
            try:
                if self.security == "starttls":
                    smtp.starttls(context=ssl.create_default_context())
                if self.user:
                    smtp.login(self.user, self.password)
            except smtplib.SMTPAuthenticationError as error:
                raise MailError("Posta sunucusu kullanıcı adını veya parolayı kabul etmedi.") from error
            except (OSError, smtplib.SMTPException) as error:
                name = type(error).__name__
                raise MailError(f"Posta sunucusuyla güvenli bağlantı kurulamadı ({name}).") from error
            yield smtp
        finally:
            try:
                smtp.quit()
            except (OSError, smtplib.SMTPException):
                smtp.close()


def deliver(smtp: smtplib.SMTP, message: EmailMessage) -> None:
    """Hand one message to the server, for exactly the one address in its To header."""
    try:
        smtp.send_message(message, from_addr=message["From"].addresses[0].addr_spec, to_addrs=[message["To"]])
    except smtplib.SMTPRecipientsRefused as error:
        code = next(iter(error.recipients.values()))[0]
        raise Refused(f"Posta sunucusu alıcıyı kabul etmedi ({code}).", 400 <= code < 500) from error
    except smtplib.SMTPResponseException as error:
        code = error.smtp_code
        raise Refused(f"Posta sunucusu iletiyi kabul etmedi ({code}).", 400 <= code < 500) from error
    except (OSError, smtplib.SMTPException) as error:
        # The connection broke, so the message may have been taken. It is not sent a second time.
        raise Refused(f"Bağlantı koptu ({type(error).__name__}).", broken=True) from error


def mail_server(env: Mapping[str, str]) -> MailServer | None:
    host = env.get("PHISHGUARD_SMTP_HOST", "").strip()
    if not host:
        return None
    security = env.get("PHISHGUARD_SMTP_SECURITY", "").strip().lower() or "starttls"
    if security not in ("starttls", "tls", "none"):
        raise ConfigError("PHISHGUARD_SMTP_SECURITY starttls, tls veya none olmalı.")
    usual = {"starttls": "587", "tls": "465", "none": "25"}[security]
    port = env.get("PHISHGUARD_SMTP_PORT", "").strip() or usual
    if not port.isdecimal() or not 0 < int(port) < 65536:
        raise ConfigError("PHISHGUARD_SMTP_PORT geçerli bir port olmalı.")
    user, password = env.get("PHISHGUARD_SMTP_USER", "").strip(), env.get("PHISHGUARD_SMTP_PASSWORD", "")
    if user and security == "none":
        raise ConfigError("Parolayla girişte PHISHGUARD_SMTP_SECURITY starttls veya tls olmalı.")
    return MailServer(host, int(port), security, user, password)


def drill_url(env: Mapping[str, str]) -> str | None:
    """Address that drill links use instead of the panel's own."""
    url = env.get("PHISHGUARD_DRILL_URL", "").strip().rstrip("/").lower()
    if not url:
        return None
    parts = urlsplit(url)
    if not parts.hostname or url != f"https://{parts.netloc}" or "@" in parts.netloc:
        raise ConfigError("PHISHGUARD_DRILL_URL https://ad.firma.com biçiminde olmalı.")
    return url
