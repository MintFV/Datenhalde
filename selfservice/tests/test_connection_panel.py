import re
from types import SimpleNamespace

from app.extensions import db
from app.models import Device, MqttAccount, Tenant
from app.mqtt.connection import connection_details


def _field_value(html: str, name: str) -> str:
    tag = re.search(rf'<input[^>]*data-connection-field="{name}"[^>]*>', html)
    assert tag is not None, f"Feld {name} fehlt"
    value = re.search(r'value="([^"]*)"', tag.group(0))
    assert value is not None
    return value.group(1)


def _tenant(test_app, tenant_id: str = "de-hh-gs-test") -> int:
    with test_app.app_context():
        tenant = Tenant(tenant_id=tenant_id, name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        return int(tenant.id)


def test_connection_panel_is_shared_by_all_pages(test_app, client, make_user, login):
    tenant_id = _tenant(test_app)
    login(make_user("panel@example.test", tenant_id=tenant_id))

    credentials = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={
            "device_id": "uwbox01",
            "device_type": "tasmota",
            "opendata_consent": "y",
        },
    )
    assert credentials.status_code == 200

    with test_app.app_context():
        device_pk = Device.query.one().id

    detail = client.get(f"/selfservice/tenant/geraete/{device_pk}")
    edit = client.get(f"/selfservice/tenant/geraete/{device_pk}/bearbeiten")
    assert detail.status_code == 200
    assert edit.status_code == 200

    for page in (credentials, detail, edit):
        html = page.data.decode()
        assert "data-connection-panel" in html
        assert "MQTT parameters" in html
        assert _field_value(html, "host") == "example.test"
        assert _field_value(html, "port") == "8883"
        assert _field_value(html, "client") == "uwbox01"
        assert _field_value(html, "user") == "de-hh-gs-test.uwbox01"
        assert _field_value(html, "topic") == "uwbox01"
        assert _field_value(html, "full-topic") == "umweltbox/de-hh-gs-test/%topic%/%prefix%/"


def test_legacy_flat_identity_shows_actual_account_and_alignment_commands(
    test_app, client, make_user, login
):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-sh-privat-sebo", name="Privat", status="active")
        db.session.add(tenant)
        db.session.flush()
        account = MqttAccount(
            tenant_id=tenant.id,
            username="de-sh-privat-uwboxsebo2",
            username_normalized="de-sh-privat-uwboxsebo2",
            role="sensor",
        )
        db.session.add(account)
        db.session.flush()
        device = Device(
            tenant_id=tenant.id,
            device_id="uwboxsebo",
            device_type="tasmota",
            mqtt_account_id=account.id,
        )
        db.session.add(device)
        db.session.commit()
        tenant_id = tenant.id
        device_pk = device.id

    login(make_user("legacy@example.test", tenant_id=tenant_id))
    response = client.get(f"/selfservice/tenant/geraete/{device_pk}")
    html = response.data.decode()

    assert response.status_code == 200
    assert _field_value(html, "user") == "de-sh-privat-uwboxsebo2"
    assert "erwarteten Identität „de-sh-privat-sebo.uwboxsebo“" in html
    assert "MqttUser de-sh-privat-sebo.uwboxsebo" in html
    assert "Topic uwboxsebo" in html
    assert "FullTopic umweltbox/de-sh-privat-sebo/%topic%/%prefix%/" in html


def test_connection_details_include_password_in_alignment_commands(test_app):
    with test_app.test_request_context("/"):
        tenant = SimpleNamespace(tenant_id="de-sh-privat-sebo")
        account = SimpleNamespace(username="de-sh-privat-uwboxsebo2", role="sensor")
        device = SimpleNamespace(device_id="uwboxsebo", device_type="tasmota")
        connection = connection_details(
            tenant,
            account=account,
            device=device,
            password="geheim123",
        )

    assert connection.username == "de-sh-privat-uwboxsebo2"
    assert connection.topic == "uwboxsebo"
    assert connection.client == "uwboxsebo"
    assert connection.full_topic == "umweltbox/de-sh-privat-sebo/%topic%/%prefix%/"
    assert connection.console_commands == (
        "Backlog Topic uwboxsebo; FullTopic umweltbox/de-sh-privat-sebo/%topic%/%prefix%/; "
        "MqttUser de-sh-privat-sebo.uwboxsebo; MqttPassword geheim123"
    )
