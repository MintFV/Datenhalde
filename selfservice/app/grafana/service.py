from __future__ import annotations

import base64
import json
import secrets
import urllib.parse
from typing import Any

import requests
from flask import current_app

DEFAULT_DATASOURCE = "InfluxDB-MintFV"
SYSTEM_FOLDER_UID = "system"


class GrafanaError(RuntimeError):
    @property
    def status(self) -> int | None:
        return self.args[1] if len(self.args) > 1 else None

    def __str__(self) -> str:
        return str(self.args[0])


def _config(key: str) -> str:
    value = current_app.config.get(key, "")
    return value if isinstance(value, str) else ""


def is_configured() -> bool:
    return bool(_config("GRAFANA_URL")) and bool(_config("GRAFANA_TOKEN"))


def can_manage_users() -> bool:
    return (
        is_configured()
        and bool(_config("GRAFANA_ADMIN_USER"))
        and bool(_config("GRAFANA_ADMIN_PASSWORD"))
    )


def _request(
    method: str,
    path: str,
    payload: dict[str, Any] | None,
    authorization: str,
) -> Any:
    base = _config("GRAFANA_URL").rstrip("/")
    if urllib.parse.urlsplit(base).scheme not in {"http", "https"}:
        raise ValueError("GRAFANA_URL muss HTTP oder HTTPS verwenden")
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": authorization,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        response = requests.request(
            method,
            f"{base}{path}",
            data=data,
            headers=headers,
            timeout=10,
        )
    except requests.RequestException as error:
        raise GrafanaError(f"{method} {path}: {error}") from error
    if response.status_code >= 400:
        raise GrafanaError(
            f"{method} {path}: HTTP {response.status_code} {response.text}",
            response.status_code,
        )
    return response.json() if response.content else None


def _api(method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
    return _request(
        method,
        path,
        payload,
        f"Bearer {_config('GRAFANA_TOKEN')}",
    )


def _admin_api(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> Any:
    credentials = base64.b64encode(
        f"{_config('GRAFANA_ADMIN_USER')}:{_config('GRAFANA_ADMIN_PASSWORD')}".encode()
    ).decode("ascii")
    return _request(method, path, payload, f"Basic {credentials}")


def tenant_folder_uid(tenant_id: str) -> str:
    return f"tenant-{tenant_id}"


def tenant_login(tenant_id: str) -> str:
    return f"tenant-{tenant_id}"


def tenant_dashboard_uid(tenant_id: str) -> str:
    return f"tenant-{tenant_id}-overview"


def ensure_folder(uid: str, title: str) -> dict[str, Any]:
    try:
        folder: dict[str, Any] = _api("GET", f"/api/folders/{uid}")
        return folder
    except GrafanaError as error:
        if error.status != 404:
            raise
    created: dict[str, Any] = _api(
        "POST",
        "/api/folders",
        {"uid": uid, "title": title},
    )
    return created


def datasource_uid(name: str = DEFAULT_DATASOURCE) -> str:
    quoted = urllib.parse.quote(name, safe="")
    data: dict[str, Any] = _api("GET", f"/api/datasources/name/{quoted}")
    uid = data.get("uid")
    if not isinstance(uid, str):
        raise GrafanaError(f"Datenquelle {name!r} hat keine UID")
    return uid


def _lookup_user(login: str) -> dict[str, Any] | None:
    quoted = urllib.parse.quote(login, safe="")
    try:
        user: dict[str, Any] = _admin_api(
            "GET",
            f"/api/users/lookup?loginOrEmail={quoted}",
        )
        return user
    except GrafanaError as error:
        if error.status != 404:
            raise
        return None


def ensure_tenant_user(tenant_id: str) -> dict[str, Any]:
    login = tenant_login(tenant_id)
    user = _lookup_user(login)
    if user is None:
        domain = _config("DOMAIN") or "localhost"
        _admin_api(
            "POST",
            "/api/admin/users",
            {
                "name": f"Tenant {tenant_id}",
                "email": f"{login}@{domain}",
                "login": login,
                "password": secrets.token_urlsafe(24),
                "OrgId": 1,
            },
        )
        user = _lookup_user(login)
    if user is None:
        raise GrafanaError(f"Grafana-Benutzer {login!r} konnte nicht angelegt werden")
    _api("PATCH", f"/api/org/users/{user['id']}", {"role": "Editor"})
    return user


def reset_tenant_password(tenant_id: str) -> str:
    user = _lookup_user(tenant_login(tenant_id))
    if user is None:
        raise GrafanaError("Grafana-Benutzer existiert nicht")
    password = secrets.token_urlsafe(18)
    _admin_api(
        "PUT",
        f"/api/admin/users/{user['id']}/password",
        {"password": password},
    )
    return password


def ensure_folder_permissions(
    folder_uid: str,
    user_id: int,
    permission: int = 2,
) -> None:
    _api(
        "POST",
        f"/api/folders/{folder_uid}/permissions",
        {"items": [{"userId": user_id, "permission": permission}]},
    )


def folder_uid_by_title(title: str) -> str | None:
    folders: list[dict[str, Any]] = _api("GET", "/api/folders?limit=100")
    for folder in folders:
        if folder.get("title") == title:
            uid = folder.get("uid")
            return uid if isinstance(uid, str) else None
    return None


def _protect_folder(folder_uid: str) -> None:
    admin = _lookup_user(_config("GRAFANA_ADMIN_USER"))
    if admin is None:
        raise GrafanaError("Grafana-Admin-Benutzer nicht gefunden")
    ensure_folder_permissions(folder_uid, admin["id"], 4)


def _save_dashboard(dashboard: dict[str, Any], folder_uid: str) -> dict[str, Any]:
    result: dict[str, Any] = _api(
        "POST",
        "/api/dashboards/db",
        {
            "dashboard": dashboard,
            "folderUid": folder_uid,
            "overwrite": True,
        },
    )
    return result


def tenant_dashboard(tenant_id: str, tenant_name: str, datasource: str) -> dict[str, Any]:
    datasource_ref = {"type": "influxdb", "uid": datasource}
    return {
        "uid": tenant_dashboard_uid(tenant_id),
        "title": f"{tenant_name} – Übersicht",
        "tags": ["tenant", tenant_id],
        "templating": {
            "list": [
                {
                    "name": "tenant",
                    "label": "Tenant",
                    "type": "constant",
                    "query": tenant_id,
                    "hide": 2,
                    "current": {"text": tenant_id, "value": tenant_id},
                }
            ]
        },
        "panels": [
            {
                "id": 1,
                "type": "timeseries",
                "title": "Messwerte",
                "datasource": datasource_ref,
                "gridPos": {"h": 9, "w": 24, "x": 0, "y": 0},
                "targets": [
                    {
                        "refId": "A",
                        "rawSql": (
                            "SELECT time, sensor_type, value FROM sensors "
                            "WHERE tenant_id = '$tenant' AND $__timeFilter(time) "
                            "ORDER BY time ASC"
                        ),
                    }
                ],
            },
            {
                "id": 2,
                "type": "table",
                "title": "Letzte Werte",
                "datasource": datasource_ref,
                "gridPos": {"h": 9, "w": 24, "x": 0, "y": 9},
                "targets": [
                    {
                        "refId": "A",
                        "rawSql": (
                            "SELECT time, device_id, sensor_type, value FROM sensors "
                            "WHERE tenant_id = '$tenant' AND $__timeFilter(time) "
                            "ORDER BY time DESC LIMIT 100"
                        ),
                    }
                ],
            },
        ],
    }


def admin_dashboard(datasource: str) -> dict[str, Any]:
    datasource_ref = {"type": "influxdb", "uid": datasource}
    return {
        "uid": "system-tenant-comparison",
        "title": "System – Tenant-Vergleich",
        "tags": ["system"],
        "templating": {
            "list": [
                {
                    "name": "tenant",
                    "label": "Tenant",
                    "type": "query",
                    "datasource": datasource_ref,
                    "query": ("SELECT DISTINCT tenant_id FROM sensors ORDER BY tenant_id ASC"),
                    "multi": True,
                    "includeAll": True,
                    "allValue": "%",
                    "refresh": 1,
                    "current": {"text": "All", "value": "$__all"},
                }
            ]
        },
        "panels": [
            {
                "id": 1,
                "type": "timeseries",
                "title": "Messwerte aller gewählten Tenants",
                "datasource": datasource_ref,
                "gridPos": {"h": 12, "w": 24, "x": 0, "y": 0},
                "targets": [
                    {
                        "refId": "A",
                        "rawSql": (
                            "SELECT time, tenant_id, sensor_type, value FROM sensors "
                            "WHERE tenant_id IN (${tenant:sqlstring}) "
                            "AND $__timeFilter(time) ORDER BY time ASC"
                        ),
                    }
                ],
            }
        ],
    }


def publish_dashboard(dashboard_uid: str) -> str:
    try:
        existing: dict[str, Any] | None = _api(
            "GET",
            f"/api/dashboards/uid/{dashboard_uid}/public-dashboards",
        )
    except GrafanaError as error:
        if error.status != 404:
            raise
        existing = None
    if existing:
        token = existing["accessToken"]
    else:
        created: dict[str, Any] = _api(
            "POST",
            f"/api/dashboards/uid/{dashboard_uid}/public-dashboards",
            {
                "isEnabled": True,
                "annotationsEnabled": False,
                "timeSelectionEnabled": False,
            },
        )
        token = created["accessToken"]
    return f"/public-dashboards/{token}"


def sync_tenant(tenant: Any) -> None:
    if not can_manage_users():
        raise GrafanaError("Grafana-Admin-Zugangsdaten fehlen")
    folder = ensure_folder(
        tenant_folder_uid(tenant.tenant_id),
        f"Tenant {tenant.tenant_id}",
    )
    user = ensure_tenant_user(tenant.tenant_id)
    ensure_folder_permissions(folder["uid"], user["id"])
    datasource = datasource_uid()
    _save_dashboard(
        tenant_dashboard(tenant.tenant_id, tenant.name, datasource),
        folder["uid"],
    )


def sync_system() -> None:
    folder = ensure_folder(SYSTEM_FOLDER_UID, "System")
    _protect_folder(folder["uid"])
    default_folder = folder_uid_by_title("MintFV")
    if default_folder:
        _protect_folder(default_folder)
    datasource = datasource_uid()
    _save_dashboard(admin_dashboard(datasource), folder["uid"])
