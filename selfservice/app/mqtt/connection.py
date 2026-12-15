from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from flask import current_app

from . import service
from .tasmota import full_topic

MQTT_PORT = 8883
MASKED_PASSWORD = "••••••••"


@dataclass(frozen=True)
class ConnectionDetails:
    host: str
    port: int
    tls: bool
    client: str
    username: str
    password: str | None
    topic: str
    full_topic: str
    topic_namespace: str | None
    console_commands: str | None
    console_id: str
    identity_note: str | None
    change_password_url: str | None
    copy_all: str


def _expected_username(tenant_id: str, role: str | None, device_id: str | None) -> str | None:
    if not role or not device_id:
        return None
    try:
        return service.mqtt_username(tenant_id, role, device_id)
    except ValueError:
        return None


def _topic_namespace(
    tenant_id: str,
    role: str | None,
    device_id: str | None,
    explicit: str | None,
) -> str | None:
    if explicit:
        return explicit
    if not role or not device_id:
        return None
    try:
        return service.topic_for(tenant_id, role, device_id)
    except ValueError:
        return None


def _alignment_backlog(
    tenant_id: str,
    device_id: str,
    expected_username: str,
    password: str | None,
) -> str:
    commands = [
        f"Topic {device_id}",
        f"FullTopic {full_topic(tenant_id)}",
        f"MqttUser {expected_username}",
    ]
    if password:
        commands.append(f"MqttPassword {password}")
    return "Backlog " + "; ".join(commands)


def _copy_all(details: ConnectionDetails) -> str:
    lines = [
        f"Host: {details.host}",
        f"Port: {details.port}",
        "MQTT TLS: aktiviert",
        f"Client: {details.client}",
        f"User: {details.username}",
    ]
    if details.password:
        lines.append(f"Password: {details.password}")
    lines.append(f"Topic: {details.topic or '—'}")
    lines.append(f"Full Topic: {details.full_topic}")
    if details.topic_namespace:
        lines.append(f"Topic-Namespace: {details.topic_namespace}")
    return "\n".join(lines)


def connection_details(
    tenant: Any,
    *,
    account: Any = None,
    device: Any = None,
    username: str | None = None,
    topic: str | None = None,
    topic_namespace: str | None = None,
    password: str | None = None,
    console_commands: str | None = None,
    console_id: str = "console-commands",
    change_password_url: str | None = None,
) -> ConnectionDetails:
    tenant_id = tenant.tenant_id
    actual_username = account.username if account is not None else (username or "")
    device_id = device.device_id if device is not None else None
    role = account.role if account is not None else None
    expected_username = _expected_username(tenant_id, role, device_id)
    namespace = _topic_namespace(tenant_id, role, device_id, topic_namespace or topic)

    identity_note = None
    if expected_username and actual_username.lower() != expected_username.lower():
        identity_note = (
            f"Der MQTT-Account heißt „{actual_username}“ und weicht von der "
            f"erwarteten Identität „{expected_username}“ ab."
        )
        if (
            console_commands is None
            and device is not None
            and getattr(device, "device_type", None) == "tasmota"
        ):
            console_commands = _alignment_backlog(
                tenant_id,
                device_id or "",
                expected_username,
                password,
            )
            console_id = "identity-backlog"

    details = ConnectionDetails(
        host=str(current_app.config["DOMAIN"]),
        port=MQTT_PORT,
        tls=True,
        client=device_id or actual_username,
        username=actual_username,
        password=password,
        topic=device_id or "",
        full_topic=full_topic(tenant_id),
        topic_namespace=namespace,
        console_commands=console_commands,
        console_id=console_id,
        identity_note=identity_note,
        change_password_url=change_password_url,
        copy_all="",
    )
    return replace(details, copy_all=_copy_all(details))
