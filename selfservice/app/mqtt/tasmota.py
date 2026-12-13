from __future__ import annotations

INVALID_PASSWORD_MESSAGE = (
    "Das Passwort enthält Zeichen, die die Tasmota-Backlog-Syntax nicht erlaubt "
    "(Semikolon, Anführungszeichen, Backslash oder Steuerzeichen)."
)


def is_tasmota_password_safe(password: str) -> bool:
    return not any(char in ';"\\' or ord(char) < 32 or ord(char) == 127 for char in password)


def full_topic(tenant_id: str) -> str:
    return f"umweltbox/{tenant_id}/%topic%/%prefix%/"


def build_tasmota_backlog(
    domain: str,
    tenant_id: str,
    device_id: str,
    username: str,
    password: str,
) -> str:
    if not is_tasmota_password_safe(password):
        raise ValueError(INVALID_PASSWORD_MESSAGE)
    return (
        f"Backlog0 MqttHost {domain}; MqttPort 8883; MqttUser {username}; "
        f"MqttPassword {password}; MqttClient {device_id}; Topic {device_id}; "
        f"FullTopic {full_topic(tenant_id)}; SetOption3 1; TelePeriod 300"
    )
