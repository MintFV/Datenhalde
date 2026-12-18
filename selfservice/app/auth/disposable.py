import json
from pathlib import Path
from typing import Any

from flask import current_app
from wtforms.validators import ValidationError

DEFAULT_FILE = Path(__file__).with_name("disposable_email_domains.json")


def _path() -> Path:
    configured = current_app.config.get("DISPOSABLE_EMAIL_DOMAINS_FILE", "")
    return Path(configured) if configured else DEFAULT_FILE


def load_disposable_domains() -> list[dict[str, Any]]:
    with _path().open(encoding="utf-8") as handle:
        data = json.load(handle)
    entries = data.get("domains", [])
    return [entry for entry in entries if isinstance(entry, dict)]


def is_disposable_email(email: str) -> bool:
    domain = email.rsplit("@", 1)[-1].strip().lower()
    if not domain:
        return False
    for entry in load_disposable_domains():
        known = str(entry.get("domain", "")).lower()
        if known and (domain == known or domain.endswith(f".{known}")):
            return True
    return False


def disposable_email_check(_form: object, field: Any) -> None:
    if is_disposable_email(str(field.data or "")):
        raise ValidationError("Wegwerf-E-Mail-Adressen sind nicht erlaubt.")
