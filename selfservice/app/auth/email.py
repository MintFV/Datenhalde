from __future__ import annotations

from html import escape
from typing import Protocol, cast

from flask import current_app, url_for
from flask_mailman import EmailMessage
from itsdangerous import URLSafeTimedSerializer


class EmailUser(Protocol):
    email: str
    display_name: str


def _cfg_str(key: str) -> str:
    config = cast(dict[str, object], current_app.config)
    value = config[key]
    if not isinstance(value, str):
        msg = f"Config key {key!r} must be a string"
        raise TypeError(msg)
    return value


def _cfg_int(key: str, default: int) -> int:
    config = cast(dict[str, object], current_app.config)
    value = config.get(key, default)
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value)

    msg = f"Config key {key!r} must be int/str"
    raise TypeError(msg)


def _get_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(_cfg_str("SECRET_KEY"))


def generate_verification_token(email: str) -> str:
    s = _get_serializer()
    return s.dumps(email, salt="email-verify")


def confirm_verification_token(token: str) -> str:
    s = _get_serializer()
    max_age = _cfg_int("EMAIL_TOKEN_MAX_AGE", 86400)
    return cast(str, s.loads(token, salt="email-verify", max_age=max_age))


def generate_reset_token(email: str) -> str:
    s = _get_serializer()
    return s.dumps(email, salt="password-reset")


def confirm_reset_token(token: str) -> str:
    s = _get_serializer()
    max_age = _cfg_int("RESET_TOKEN_MAX_AGE", 3600)
    return cast(str, s.loads(token, salt="password-reset", max_age=max_age))


def _send_email(to: str, subject: str, html_body: str) -> None:
    """Sendet eine E-Mail über Flask-Mailman (interner smtp-relay Container)."""
    msg = EmailMessage(
        subject=subject,
        body=html_body,
        to=[to],
    )
    msg.content_subtype = "html"
    msg.send()


def send_verification_email(user: EmailUser) -> None:
    token = generate_verification_token(user.email)
    domain = _cfg_str("DOMAIN")
    verify_path = url_for("auth.verify_email", token=token)
    verify_url = f"https://{domain}{verify_path}"

    html = f'''
    <h2>E-Mail-Adresse bestätigen</h2>
    <p>Hallo {escape(user.display_name)},</p>
        <p>
            bitte bestätige deine E-Mail-Adresse,
            indem du auf den folgenden Link klickst:
        </p>
    <p><a href="{verify_url}">{verify_url}</a></p>
    <p>Dieser Link ist 24 Stunden gültig.</p>
        <p>
            Falls du dich nicht registriert hast,
            kannst du diese E-Mail ignorieren.
        </p>
    <br>
    <p>MintFV Selfservice</p>
    '''
    _send_email(user.email, "MintFV – E-Mail-Adresse bestätigen", html)


def send_tenant_request_email(
    to_email: str,
    tenant_name: str,
    tenant_id: str,
    requester_name: str,
    requester_email: str,
) -> None:
    domain = _cfg_str("DOMAIN")
    admin_url = f"https://{domain}{url_for('tenant.admin_tenants')}"
    html = f'''
    <h2>Neuer Tenant-Antrag</h2>
    <p><strong>{escape(requester_name)}</strong>
       ({escape(requester_email)}) beantragt den Tenant
       <strong>{escape(tenant_name)}</strong>
       (<code>{escape(tenant_id)}</code>).</p>
    <p>Freigabe oder Rückfrage: <a href="{admin_url}">{admin_url}</a></p>
    <br>
    <p>MintFV Selfservice</p>
    '''
    _send_email(to_email, "MintFV – Neuer Tenant-Antrag", html)


def send_tenant_query_email(
    to_email: str,
    tenant_name: str,
    tenant_id: str,
    message: str,
) -> None:
    body = escape(message).replace("\n", "<br>")
    html = f"""
    <h2>Rückfrage zu Deinem Tenant-Antrag</h2>
    <p>Zu Deinem Antrag für <strong>{escape(tenant_name)}</strong>
       (<code>{escape(tenant_id)}</code>) gibt es eine Rückfrage:</p>
    <p>{body}</p>
    <p>Du kannst im MintFV Selfservice antworten bzw. den Antrag anpassen.</p>
    <br>
    <p>MintFV Selfservice</p>
    """
    _send_email(to_email, "MintFV – Rückfrage zu Deinem Tenant-Antrag", html)


def send_tenant_invitation_email(
    user: EmailUser,
    tenant_name: str,
    tenant_id: str,
    role: str,
    inviter_name: str,
) -> None:
    domain = _cfg_str("DOMAIN")
    login_url = f"https://{domain}{url_for('auth.login')}"

    html = f'''
    <h2>Einladung in einen Tenant</h2>
    <p>Hallo {escape(user.display_name)},</p>
    <p>{escape(inviter_name)} hat dich als <strong>{escape(role)}</strong>
       in den Tenant <strong>{escape(tenant_name)}</strong>
       (<code>{escape(tenant_id)}</code>) eingeladen.</p>
    <p><a href="{login_url}">{login_url}</a></p>
    <br>
    <p>MintFV Selfservice</p>
    '''
    _send_email(user.email, "MintFV – Einladung in einen Tenant", html)


def send_reset_email(user: EmailUser) -> None:
    token = generate_reset_token(user.email)
    domain = _cfg_str("DOMAIN")
    reset_path = url_for("auth.reset_password", token=token)
    reset_url = f"https://{domain}{reset_path}"

    html = f'''
    <h2>Passwort zurücksetzen</h2>
    <p>Hallo {escape(user.display_name)},</p>
    <p>du hast eine Anfrage zum Zurücksetzen deines Passworts gestellt.
       Klicke auf den folgenden Link, um ein neues Passwort zu setzen:</p>
    <p><a href="{reset_url}">{reset_url}</a></p>
    <p>Dieser Link ist 1 Stunde gültig.</p>
        <p>
            Falls du diese Anfrage nicht gestellt hast,
            kannst du diese E-Mail ignorieren.
        </p>
    <br>
    <p>MintFV Selfservice</p>
    '''
    _send_email(user.email, "MintFV – Passwort zurücksetzen", html)
