import pytest

from app.grafana import service


def test_ensure_folder_creates_when_missing(test_app, monkeypatch):
    calls = []

    def fake_api(method, path, payload=None):
        calls.append((method, path, payload))
        if method == "GET":
            raise service.GrafanaError("not found", 404)
        return {"uid": "tenant-x", "id": 5}

    monkeypatch.setattr(service, "_api", fake_api)

    with test_app.app_context():
        folder = service.ensure_folder("tenant-x", "Tenant x")

    assert folder["uid"] == "tenant-x"
    assert calls[-1] == ("POST", "/api/folders", {"uid": "tenant-x", "title": "Tenant x"})


def test_ensure_folder_reuses_existing(test_app, monkeypatch):
    calls = []

    def fake_api(method, path, payload=None):
        calls.append((method, path, payload))
        return {"uid": "tenant-x", "id": 5}

    monkeypatch.setattr(service, "_api", fake_api)

    with test_app.app_context():
        service.ensure_folder("tenant-x", "Tenant x")

    assert [call[0] for call in calls] == ["GET"]


def test_ensure_tenant_user_creates_and_sets_editor(test_app, monkeypatch):
    calls = []
    lookup_count = 0

    def fake_admin_api(method, path, payload=None):
        nonlocal lookup_count
        calls.append((method, path, payload))
        if method == "GET":
            lookup_count += 1
            if lookup_count == 1:
                raise service.GrafanaError("not found", 404)
            return {"id": 7, "login": "tenant-x"}
        return {}

    def fake_api(method, path, payload=None):
        calls.append((method, path, payload))
        return {}

    monkeypatch.setattr(service, "_admin_api", fake_admin_api)
    monkeypatch.setattr(service, "_api", fake_api)

    with test_app.app_context():
        user = service.ensure_tenant_user("x")

    assert user["id"] == 7
    create = [call for call in calls if call[1] == "/api/admin/users"]
    assert len(create) == 1
    assert create[0][2]["login"] == "tenant-x"
    assert ("PATCH", "/api/org/users/7", {"role": "Editor"}) in calls


def test_ensure_folder_permissions_is_tenant_scoped(test_app, monkeypatch):
    calls = []
    monkeypatch.setattr(
        service,
        "_api",
        lambda method, path, payload=None: calls.append((method, path, payload)) or {},
    )

    with test_app.app_context():
        service.ensure_folder_permissions("tenant-x", 7)

    assert calls == [
        (
            "POST",
            "/api/folders/tenant-x/permissions",
            {"items": [{"userId": 7, "permission": 2}]},
        )
    ]


def test_sync_system_protects_system_and_default_folder(test_app, monkeypatch):
    protected = []
    monkeypatch.setattr(service, "ensure_folder", lambda uid, title: {"uid": uid})
    monkeypatch.setattr(service, "datasource_uid", lambda: "ds-uid")
    monkeypatch.setattr(service, "_lookup_user", lambda login: {"id": 1})
    monkeypatch.setattr(
        service,
        "ensure_folder_permissions",
        lambda uid, user_id, permission=2: protected.append((uid, user_id, permission)),
    )
    monkeypatch.setattr(service, "folder_uid_by_title", lambda title: "mintfv-uid")
    monkeypatch.setattr(service, "_save_dashboard", lambda dashboard, folder: None)

    with test_app.app_context():
        service.sync_system()

    assert protected == [("system", 1, 4), ("mintfv-uid", 1, 4)]


def test_tenant_dashboard_has_constant_tenant_and_fixed_source():
    dashboard = service.tenant_dashboard("de-hh-gs-test", "Testschule", "ds-uid")

    variable = dashboard["templating"]["list"][0]
    assert variable["type"] == "constant"
    assert variable["hide"] == 2
    assert variable["query"] == "de-hh-gs-test"

    for panel in dashboard["panels"]:
        assert panel["datasource"] == {"type": "influxdb", "uid": "ds-uid"}
        assert "$tenant" in panel["targets"][0]["rawSql"]


def test_admin_dashboard_compares_multiple_tenants():
    dashboard = service.admin_dashboard("ds-uid")

    variable = dashboard["templating"]["list"][0]
    assert variable["type"] == "query"
    assert variable["multi"] is True
    assert variable["includeAll"] is True
    assert "tenant_id" in variable["query"]

    query = dashboard["panels"][0]["targets"][0]["rawSql"]
    assert "${tenant:sqlstring}" in query


def test_publish_dashboard_creates_and_reuses_token(test_app, monkeypatch):
    calls = []

    def fake_api(method, path, payload=None):
        calls.append((method, path, payload))
        if method == "GET" and len(calls) == 1:
            raise service.GrafanaError("not found", 404)
        if method == "GET":
            return {"accessToken": "token-1"}
        return {"accessToken": "token-1"}

    monkeypatch.setattr(service, "_api", fake_api)

    with test_app.app_context():
        first = service.publish_dashboard("dashboard-uid")
        second = service.publish_dashboard("dashboard-uid")

    assert first == "/public-dashboards/token-1"
    assert second == "/public-dashboards/token-1"
    posts = [call for call in calls if call[0] == "POST"]
    assert len(posts) == 1


def test_sync_tenant_orchestrates_folder_user_permissions_and_dashboard(test_app, monkeypatch):
    saved = []
    monkeypatch.setattr(service, "can_manage_users", lambda: True)
    monkeypatch.setattr(service, "ensure_folder", lambda uid, title: {"uid": uid})
    monkeypatch.setattr(service, "ensure_tenant_user", lambda tenant_id: {"id": 7})
    monkeypatch.setattr(
        service,
        "ensure_folder_permissions",
        lambda uid, user_id: saved.append(("permissions", uid, user_id)),
    )
    monkeypatch.setattr(service, "datasource_uid", lambda: "ds-uid")
    monkeypatch.setattr(
        service,
        "_save_dashboard",
        lambda dashboard, folder_uid: saved.append(("dashboard", folder_uid, dashboard["uid"])),
    )

    class Tenant:
        tenant_id = "de-hh-gs-test"
        name = "Testschule"

    with test_app.app_context():
        service.sync_tenant(Tenant())

    assert saved == [
        ("permissions", "tenant-de-hh-gs-test", 7),
        ("dashboard", "tenant-de-hh-gs-test", "tenant-de-hh-gs-test-overview"),
    ]


def test_sync_tenant_skips_without_configuration(test_app):
    with test_app.app_context():
        assert service.is_configured() is False


@pytest.mark.parametrize("status", [500])
def test_errors_other_than_404_are_propagated(test_app, monkeypatch, status):
    def fake_api(method, path, payload=None):
        raise service.GrafanaError("boom", status)

    monkeypatch.setattr(service, "_api", fake_api)

    with test_app.app_context(), pytest.raises(service.GrafanaError):
        service.ensure_folder("tenant-x", "Tenant x")


def test_request_rejects_non_http_scheme(test_app):
    test_app.config.update(GRAFANA_URL="file:///tmp/grafana", GRAFANA_TOKEN="test")

    with test_app.app_context(), pytest.raises(ValueError, match="HTTP oder HTTPS"):
        service.datasource_uid()
