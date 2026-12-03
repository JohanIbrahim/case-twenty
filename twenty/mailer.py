"""Password-reset mail, sent from the player's own email account (only if they added one in Settings)."""
import smtplib
import ssl
from email.message import EmailMessage

from twenty import settings

# Mail servers guessed from the address. Anything else: the player fills in server and port ("Other provider").
PROVIDERS = {
    "gmail.com": ("Gmail", "smtp.gmail.com", 587),
    "googlemail.com": ("Gmail", "smtp.gmail.com", 587),
    "outlook.com": ("Outlook", "smtp-mail.outlook.com", 587),
    "hotmail.com": ("Outlook", "smtp-mail.outlook.com", 587),
    "live.com": ("Outlook", "smtp-mail.outlook.com", 587),
    "msn.com": ("Outlook", "smtp-mail.outlook.com", 587),
    "yahoo.com": ("Yahoo", "smtp.mail.yahoo.com", 465),
    "ymail.com": ("Yahoo", "smtp.mail.yahoo.com", 465),
}


def guess(address: str | None) -> dict | None:
    domain = (address or "").rsplit("@", 1)[-1].strip().lower()
    if domain in PROVIDERS:
        name, host, port = PROVIDERS[domain]
        return {"provider": name, "host": host, "port": port}
    return None


def server(mail_from: str | None, host: str | None, port: str | int | None) -> tuple[str, int] | None:
    if host:
        return host.strip(), int(port or 587)
    found = guess(mail_from)
    return (found["host"], found["port"]) if found else None


def security(port: int) -> str:
    """starttls (587), ssl (465) or none (local test mailboxes such as Mailpit). MAIL_SECURITY overrides."""
    chosen = (settings.get("MAIL_SECURITY") or "").lower()
    if chosen in ("starttls", "ssl", "none"):
        return chosen
    return "ssl" if port == 465 else "none" if port in (25, 1025) else "starttls"


def current() -> dict:
    mail_from = settings.get("MAIL_FROM")
    where = server(mail_from, settings.get("MAIL_HOST"), settings.get("MAIL_PORT"))
    return {"from": mail_from, "password": settings.get("MAIL_PASSWORD"), "server": where}


def enabled() -> bool:
    cfg = current()
    if not cfg["from"] or not cfg["server"]:
        return False
    return bool(cfg["password"]) or security(cfg["server"][1]) == "none"


def _deliver(mail_from: str, password: str | None, where: tuple[str, int], message: EmailMessage) -> None:
    host, port = where
    mode = security(port)
    if mode == "ssl":
        with smtplib.SMTP_SSL(host, port, timeout=20, context=ssl.create_default_context()) as smtp:
            if password:
                smtp.login(mail_from, password)
            smtp.send_message(message)
        return
    with smtplib.SMTP(host, port, timeout=20) as smtp:
        if mode == "starttls":
            smtp.starttls(context=ssl.create_default_context())
        if password:
            smtp.login(mail_from, password)
        smtp.send_message(message)


def _message(mail_from: str, to: str, subject: str, body: str) -> EmailMessage:
    message = EmailMessage()
    message["From"] = f"Case Twenty <{mail_from}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    return message


def send(to: str, subject: str, body: str) -> None:
    cfg = current()
    _deliver(cfg["from"], cfg["password"], cfg["server"], _message(cfg["from"], to, subject, body))


def send_test(mail_from: str, password: str | None, host: str | None, port: str | int | None) -> tuple[bool, str]:
    """Send a test message to the same address. Returns (ok, message for the player)."""
    where = server(mail_from, host, port)
    if not where:
        return False, "We couldn't guess the mail server for this address. Use 'Other provider' to enter it."
    try:
        _deliver(mail_from, password, where, _message(
            mail_from, mail_from, "Case Twenty: test email",
            "This is a test from Case Twenty. Password reset emails will be sent like this one.\n"))
        return True, f"Test email sent to {mail_from}. Check your inbox."
    except smtplib.SMTPAuthenticationError:
        return False, ("The mail server rejected the login. Use an app password, not your normal password "
                       "(Gmail: Google Account > Security > 2-Step Verification > App passwords).")
    except (smtplib.SMTPException, OSError) as error:
        return False, f"Couldn't send the test email ({error.__class__.__name__}). Check the address, server and port."
