"""
MQTT User & ACL Management Service

Portierung der Logik aus manage_mqtt_users.sh nach Python.
Manipuliert mosquitto.passwd und mosquitto.acl direkt und
signalisiert dem mosquitto-reload Sidecar via Touch-Datei.
"""

import base64
import fcntl
import hashlib
import logging
import os
import re
import secrets
import time
from collections.abc import Callable

from flask import current_app

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Mosquitto-kompatibles Passwort-Hashing (PBKDF2-SHA512)
# Format: $7$101$<base64-salt>$<base64-hash>
# ---------------------------------------------------------------------------


def _generate_mosquitto_hash(password: str) -> str:
    """Erzeugt einen Mosquitto-kompatiblen PBKDF2-SHA512 Hash.

    Mosquitto 2.x nutzt: $7$<iterations>$<base64-salt>$<base64-hash>
    - Algorithmus: PBKDF2 mit SHA-512
    - Iterations: 101 (Mosquitto-Standard)
    - Salt: 12 Bytes zufällig
    """
    iterations = 101
    salt = secrets.token_bytes(12)
    dk = hashlib.pbkdf2_hmac(
        "sha512",
        password.encode("utf-8"),
        salt,
        iterations,
        dklen=64,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    hash_b64 = base64.b64encode(dk).decode("ascii")
    return f"$7${iterations}${salt_b64}${hash_b64}"


# ---------------------------------------------------------------------------
# Datei-Operationen mit File-Locking
# ---------------------------------------------------------------------------


def _read_file_locked(filepath: str) -> str:
    """Liest eine Datei mit Shared Lock."""
    with open(filepath, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        try:
            f.seek(0)
            return f.read()
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _modify_file_locked(filepath: str, transform: Callable[[str], str]) -> None:
    """Führt Read-Modify-Write unter einem einzigen Exclusive Lock aus.

    Die Datei wird atomar mit ``O_CREAT|O_RDWR`` geöffnet und danach unter
    ``LOCK_EX`` gelesen und überschrieben. ``a+`` würde Schreiben trotz
    ``seek(0)`` an das Dateiende hängen.
    """
    fd = os.open(filepath, os.O_RDWR | os.O_CREAT, 0o660)
    with os.fdopen(fd, "r+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.seek(0)
            content = f.read()
            new_content = transform(content)
            if new_content != content:
                f.seek(0)
                f.write(new_content)
                f.truncate()
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _signal_reload():
    """Erzeugt eine Trigger-Datei im Reload-Verzeichnis,
    die vom mosquitto-reload Sidecar erkannt wird."""
    reload_dir = current_app.config["MOSQUITTO_RELOAD_DIR"]
    trigger_file = os.path.join(reload_dir, "reload.trigger")
    with open(trigger_file, "w", encoding="utf-8") as f:
        f.write(str(time.time()))
    logger.info("Mosquitto-Reload signalisiert")


# ---------------------------------------------------------------------------
# Passwort-Datei Verwaltung (mosquitto.passwd)
# ---------------------------------------------------------------------------


def _get_passwd_path() -> str:
    return current_app.config["MOSQUITTO_PASSWD_FILE"]


def _get_acl_path() -> str:
    return current_app.config["MOSQUITTO_ACL_FILE"]


def create_mqtt_user(username: str, password: str) -> bool:
    """Erstellt oder aktualisiert einen MQTT-Benutzer in der passwd-Datei."""
    password_hash = _generate_mosquitto_hash(password)
    new_line = f"{username}:{password_hash}"

    def transform(content: str) -> str:
        lines = content.splitlines()
        for i, line in enumerate(lines):
            if line.startswith(f"{username}:"):
                lines[i] = new_line
                break
        else:
            lines.append(new_line)
        return "\n".join(lines) + "\n"

    _modify_file_locked(_get_passwd_path(), transform)
    logger.info("MQTT-Benutzer erstellt/aktualisiert: %s", username)
    return True


def delete_mqtt_user(username: str) -> bool:
    """Löscht einen MQTT-Benutzer aus der passwd-Datei."""
    deleted = False

    def transform(content: str) -> str:
        nonlocal deleted
        lines = content.splitlines()
        new_lines = [line for line in lines if not line.startswith(f"{username}:")]
        if len(new_lines) == len(lines):
            return content
        deleted = True
        return "\n".join(new_lines) + "\n"

    _modify_file_locked(_get_passwd_path(), transform)
    if deleted:
        logger.info("MQTT-Benutzer gelöscht: %s", username)
    return deleted


def mqtt_user_exists(username: str) -> bool:
    """Prüft ob ein MQTT-Benutzer existiert (case-insensitive)."""
    content = _read_file_locked(_get_passwd_path())
    target = normalize_identifier(username)
    for line in content.splitlines():
        name, separator, _ = line.partition(":")
        if separator and normalize_identifier(name) == target:
            return True
    return False


# ---------------------------------------------------------------------------
# ACL-Datei Verwaltung (mosquitto.acl)
# ---------------------------------------------------------------------------


def normalize_identifier(value: str) -> str:
    return value.strip().lower()


def mqtt_username(
    tenant_id: str,
    role: str,
    device_id: str | None = None,
) -> str:
    if role == "sensor":
        if not device_id:
            raise ValueError("Für die Sensor-Rolle ist ein Gerät erforderlich.")
        return f"{tenant_id}.{device_id}"
    if role in ("admin", "nodered"):
        return f"{tenant_id}.{role}"
    raise ValueError(f"Unbekannte MQTT-Rolle: {role}")


def topic_for(
    tenant_id: str,
    role: str,
    device_id: str | None = None,
) -> str:
    if role in ("admin", "nodered"):
        return f"umweltbox/{tenant_id}"
    if role == "sensor":
        if not device_id:
            raise ValueError("Für die Sensor-Rolle ist ein Gerät erforderlich.")
        return f"umweltbox/{tenant_id}/{device_id}"
    raise ValueError(f"Unbekannte MQTT-Rolle: {role}")


def _acl_topic_lines(
    tenant_id: str,
    role: str,
    device_id: str | None,
) -> list[str]:
    if role == "admin":
        return [
            f"topic readwrite umweltbox/{tenant_id}/#",
            "topic read $SYS/broker/version",
        ]
    if role == "sensor":
        if not device_id:
            raise ValueError("Für die Sensor-Rolle ist ein Gerät erforderlich.")
        return [
            f"topic write umweltbox/{tenant_id}/{device_id}/#",
            f"topic read umweltbox/{tenant_id}/{device_id}/cmnd/#",
            "topic read $SYS/broker/version",
        ]
    if role == "nodered":
        return [
            f"topic read umweltbox/{tenant_id}/#",
            "topic read $SYS/broker/version",
        ]
    raise ValueError(f"Unbekannte MQTT-Rolle: {role}")


def add_acl_rules(
    username: str,
    tenant_id: str,
    role: str = "admin",
    device_id: str | None = None,
):
    topic_lines = _acl_topic_lines(tenant_id, role, device_id)

    def transform(content: str) -> str:
        if re.search(rf"^user {re.escape(username)}$", content, re.MULTILINE):
            return content
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        entry = f"\n# Selfservice: {timestamp}\nuser {username}\n"
        entry += "\n".join(topic_lines) + "\n"
        return content.rstrip("\n") + "\n" + entry

    _modify_file_locked(_get_acl_path(), transform)
    logger.info("ACL-Regeln hinzugefügt für: %s (Rolle: %s)", username, role)


def remove_acl_rules(username: str):
    """Entfernt alle ACL-Regeln für einen Benutzer."""

    def transform(content: str) -> str:
        lines = content.splitlines()
        new_lines: list[str] = []
        skip = False
        for line in lines:
            if line.strip() == f"user {username}":
                # Vorherige Kommentarzeile entfernen falls vom Selfservice
                if new_lines and new_lines[-1].startswith("# Selfservice:"):
                    new_lines.pop()
                # Auch Kommentar aus manage_mqtt_users.sh erkennen
                if new_lines and new_lines[-1].startswith("# Added via script:"):
                    new_lines.pop()
                skip = True
                continue
            if skip:
                if line.strip().startswith("topic "):
                    continue  # Topic-Zeilen überspringen
                skip = False
            new_lines.append(line)

        # Überschüssige Leerzeilen bereinigen
        cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(new_lines))
        return cleaned.strip() + "\n"

    _modify_file_locked(_get_acl_path(), transform)
    logger.info("ACL-Regeln entfernt für: %s", username)


# ---------------------------------------------------------------------------
# Kombinierte Operationen (User + ACL + Reload)
# ---------------------------------------------------------------------------


def provision_mqtt_account(
    password: str,
    tenant_id: str,
    role: str = "admin",
    device_id: str | None = None,
) -> str:
    """Erstellt MQTT-User + ACL-Regeln + signalisiert Reload."""
    username = mqtt_username(tenant_id, role, device_id)
    _acl_topic_lines(tenant_id, role, device_id)
    create_mqtt_user(username, password)
    remove_acl_rules(username)
    add_acl_rules(username, tenant_id, role, device_id)
    _signal_reload()
    return username


def deprovision_mqtt_account(username: str) -> bool:
    """Löscht MQTT-User + ACL-Regeln + signalisiert Reload."""
    deleted = delete_mqtt_user(username)
    remove_acl_rules(username)
    if deleted:
        _signal_reload()
    return deleted


def change_mqtt_password(username: str, new_password: str) -> bool:
    """Ändert das Passwort eines MQTT-Benutzers."""
    if not mqtt_user_exists(username):
        return False
    create_mqtt_user(username, new_password)
    _signal_reload()
    return True
