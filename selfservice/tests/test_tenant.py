from app.extensions import db
from app.models import Device, MqttAccount, Tenant, TenantMembership, User


def test_tenant_request_creates_pending_and_assigns_user(test_app, client, make_user, login):
    user_id = make_user("user1@example.test")
    login(user_id)

    response = client.post(
        "/selfservice/tenant/beantragen",
        data={
            "name": "Gymnasium Max Planck",
            "school_type": "gym",
            "bundesland": "by",
            "city": "München",
            "contact_email": "kontakt@example.com",
            "lat": "48.1351",
            "lon": "11.5820",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    with test_app.app_context():
        tenant = Tenant.query.one()
        user = db.session.get(User, user_id)
        assert tenant.status == "pending"
        assert tenant.tenant_id == "de-by-gym-gymnasium-max-planck"
        assert user.tenant_id == tenant.id
        membership = TenantMembership.query.filter_by(user_id=user_id, tenant_id=tenant.id).one()
        assert membership.role == "tenant-admin"


def test_non_admin_cannot_approve(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(
            tenant_id="de-hh-gs-test",
            name="Testschule",
            status="pending",
        )
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("user2@example.test"))
    response = client.post(f"/selfservice/admin/tenants/{tenant_id}/freigeben")

    assert response.status_code == 403
    with test_app.app_context():
        assert db.session.get(Tenant, tenant_id).status == "pending"


def test_admin_can_approve_and_suspend(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="pending")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("admin@example.test", role="admin"))
    assert client.post(f"/selfservice/admin/tenants/{tenant_id}/freigeben").status_code == 302
    with test_app.app_context():
        assert db.session.get(Tenant, tenant_id).status == "active"

    assert client.post(f"/selfservice/admin/tenants/{tenant_id}/suspendieren").status_code == 302
    with test_app.app_context():
        assert db.session.get(Tenant, tenant_id).status == "suspended"


def test_device_crud_is_scoped_to_tenant(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    owner_id = make_user("owner@example.test", tenant_id=tenant_id)
    other_id = make_user("other@example.test")
    login(owner_id)

    response = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={
            "device_id": "esp-klassenraum",
            "device_type": "tasmota",
            "description": "BME280",
            "mqtt_account_id": "",
            "opendata_consent": "y",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    with test_app.app_context():
        device = Device.query.one()
        assert device.device_id == "esp-klassenraum"
        device_id = device.id

    login(other_id)
    assert client.get(f"/selfservice/tenant/geraete/{device_id}/bearbeiten").status_code == 403


def test_device_detail_shows_device_data(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        account = MqttAccount(
            tenant_id=tenant_id,
            username="de-hh-gs-test.uwbox01",
            username_normalized="de-hh-gs-test.uwbox01",
            role="sensor",
        )
        db.session.add(account)
        db.session.flush()
        device = Device(
            tenant_id=tenant_id,
            device_id="uwbox01",
            device_type="tasmota",
            description="BME280",
            mqtt_account_id=account.id,
        )
        db.session.add(device)
        db.session.commit()
        device_pk = device.id

    login(make_user("detail@example.test", tenant_id=tenant_id))
    response = client.get(f"/selfservice/tenant/geraete/{device_pk}")

    assert response.status_code == 200
    html = response.data.decode()
    assert "uwbox01" in html
    assert "tasmota" in html
    assert "BME280" in html
    assert "de-hh-gs-test.uwbox01" in html
    assert "sensor" in html
    assert "Verbindungsdaten" in html
    assert "umweltbox/de-hh-gs-test/%topic%/%prefix%/" in html
    assert f"/selfservice/tenant/geraete/{device_pk}/bearbeiten" in html
    assert "<form" not in html


def test_device_detail_forbidden_for_other_user(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        device = Device(tenant_id=tenant_id, device_id="uwbox01", device_type="tasmota")
        db.session.add(device)
        db.session.commit()
        device_pk = device.id

    login(make_user("outsider@example.test"))
    assert client.get(f"/selfservice/tenant/geraete/{device_pk}").status_code == 403


def test_device_detail_unknown_device_is_404(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("detail-404@example.test", tenant_id=tenant_id))
    assert client.get("/selfservice/tenant/geraete/999999").status_code == 404


def test_overview_shows_icon_actions(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        device = Device(tenant_id=tenant_id, device_id="uwbox01", device_type="tasmota")
        db.session.add(device)
        db.session.commit()
        device_pk = device.id

    login(make_user("overview@example.test", tenant_id=tenant_id))
    response = client.get("/selfservice/tenant/uebersicht")

    assert response.status_code == 200
    html = response.data.decode()
    assert "bi-eye" in html
    assert "bi-pencil" in html
    assert "bi-trash" in html
    assert 'aria-label="Anzeigen"' in html
    assert 'aria-label="Bearbeiten"' in html
    assert 'aria-label="Löschen"' in html
    assert f"/selfservice/tenant/geraete/{device_pk}" in html


def test_private_tenant_form_prefills_display_name_when_valid(test_app, client, make_user, login):
    user_id = make_user("prefill@example.com")
    login(user_id)

    response = client.get("/selfservice/tenant/privat")
    html = response.data.decode()

    assert 'value="prefill"' in html
    assert "readonly" in html
    assert "kann hier nicht geändert werden" in html


def test_private_tenant_ignores_submitted_handle_when_derived(test_app, client, make_user, login):
    user_id = make_user("derived@example.com")
    login(user_id)

    client.post(
        "/selfservice/tenant/privat",
        data={
            "bundesland": "hh",
            "identifier_choice": "handle",
            "handle": "manipuliert",
            "confirm_public": "y",
            "submit_create": "Tenant anlegen",
        },
        follow_redirects=True,
    )

    with test_app.app_context():
        tenant = Tenant.query.one()
        assert tenant.tenant_id == "de-hh-privat-derived"


def test_private_tenant_form_skips_invalid_display_name(test_app, client, make_user, login):
    user_id = make_user("invalid@example.com")
    with test_app.app_context():
        user = db.session.get(User, user_id)
        user.display_name = "Max Mustermann"
        db.session.commit()
    login(user_id)

    response = client.get("/selfservice/tenant/privat")

    assert 'value="Max Mustermann"' not in response.data.decode()


def test_private_tenant_form_locks_existing_handle(test_app, client, make_user, login):
    user_id = make_user("lock@example.com")
    with test_app.app_context():
        user = db.session.get(User, user_id)
        user.handle = "Peddy"
        user.handle_normalized = "peddy"
        db.session.commit()

    login(user_id)
    response = client.get("/selfservice/tenant/privat")
    html = response.data.decode()

    assert 'value="Peddy"' in html
    assert "readonly" in html
    assert "kann hier nicht geändert werden" in html


def test_private_tenant_uses_locked_handle(test_app, client, make_user, login):
    user_id = make_user("lock@example.com")
    with test_app.app_context():
        user = db.session.get(User, user_id)
        user.handle = "Peddy"
        user.handle_normalized = "peddy"
        db.session.commit()

    login(user_id)
    client.post(
        "/selfservice/tenant/privat",
        data={
            "bundesland": "hh",
            "identifier_choice": "handle",
            "handle": "Anderer",
            "confirm_public": "y",
            "submit_create": "Tenant anlegen",
        },
        follow_redirects=True,
    )

    with test_app.app_context():
        tenant = Tenant.query.one()
        assert tenant.tenant_id == "de-hh-privat-peddy"


def test_private_tenant_preview_does_not_create(test_app, client, make_user, login):
    user_id = make_user("peddy@gmx.net")
    login(user_id)

    response = client.post(
        "/selfservice/tenant/privat",
        data={
            "name": "Peddys Box",
            "bundesland": "hh",
            "city": "Hamburg",
            "identifier_choice": "handle",
            "handle": "Peddy",
            "submit_preview": "Vorschau anzeigen",
        },
    )

    assert response.status_code == 200
    assert b"de-hh-privat-peddy" in response.data
    with test_app.app_context():
        assert Tenant.query.count() == 0


def test_private_tenant_email_preview(test_app, client, make_user, login):
    user_id = make_user("peddy@gmx.net")
    login(user_id)

    response = client.post(
        "/selfservice/tenant/privat",
        data={
            "bundesland": "hh",
            "identifier_choice": "email",
            "submit_preview": "Vorschau anzeigen",
        },
    )

    assert b"de-hh-privat-peddy-gmx-net" in response.data


def test_private_tenant_requires_confirmation(test_app, client, make_user, login):
    user_id = make_user("peddy@gmx.net")
    login(user_id)

    client.post(
        "/selfservice/tenant/privat",
        data={
            "bundesland": "hh",
            "identifier_choice": "handle",
            "handle": "Peddy",
            "submit_create": "Tenant anlegen",
        },
        follow_redirects=True,
    )

    with test_app.app_context():
        assert Tenant.query.count() == 0


def test_private_tenant_creation_links_membership(test_app, client, make_user, login):
    user_id = make_user("peddy@gmx.net")
    login(user_id)

    response = client.post(
        "/selfservice/tenant/privat",
        data={
            "name": "Peddys Box",
            "bundesland": "hh",
            "city": "Hamburg",
            "identifier_choice": "handle",
            "handle": "Peddy",
            "confirm_public": "y",
            "submit_create": "Tenant anlegen",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    with test_app.app_context():
        tenant = Tenant.query.one()
        user = db.session.get(User, user_id)
        assert tenant.tenant_id == "de-hh-privat-peddy"
        assert tenant.school_type == "privat"
        assert user.handle == "peddy"
        assert user.handle_normalized == "peddy"
        membership = TenantMembership.query.filter_by(user_id=user_id, tenant_id=tenant.id).one()
        assert membership.role == "tenant-admin"


def test_institutional_request_notifies_platform_admin(
    test_app, client, make_user, login, monkeypatch
):
    test_app.config["PLATFORM_ADMIN_EMAIL"] = "platform@example.com"
    sent = []
    monkeypatch.setattr(
        "app.tenant.routes.send_tenant_request_email",
        lambda *args: sent.append(args),
    )
    login(make_user("applicant@example.com"))

    client.post(
        "/selfservice/tenant/beantragen",
        data={
            "name": "Gymnasium Max Planck",
            "school_type": "gym",
            "bundesland": "by",
            "city": "München",
        },
        follow_redirects=True,
    )

    assert len(sent) == 1
    assert sent[0][0] == "platform@example.com"


def test_tenant_settings_ignore_tenant_id_change(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    user_id = make_user("admin@example.com", tenant_id=tenant_id)
    login(user_id)

    response = client.post(
        f"/selfservice/tenant/{tenant_id}/einstellungen",
        data={
            "tenant_id": "de-hh-hacked",
            "name": "Neuer Name",
            "city": "Hamburg",
            "members_can_manage_devices": "y",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    with test_app.app_context():
        tenant = db.session.get(Tenant, tenant_id)
        assert tenant.tenant_id == "de-hh-gs-test"
        assert tenant.name == "Neuer Name"


def test_platform_admin_sends_tenant_query(test_app, client, make_user, login, monkeypatch):
    with test_app.app_context():
        tenant = Tenant(
            tenant_id="de-hh-gs-test",
            name="Testschule",
            contact_email="kontakt@example.com",
            status="pending",
        )
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    admin_id = make_user("platform@example.test", role="admin")
    sent = []
    monkeypatch.setattr(
        "app.tenant.routes.send_tenant_query_email",
        lambda *args: sent.append(args),
    )
    login(admin_id)

    response = client.post(
        f"/selfservice/admin/tenants/{tenant_id}/rueckfrage",
        data={"message": "Bitte ergänzen"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert sent == [("kontakt@example.com", "Testschule", "de-hh-gs-test", "Bitte ergänzen")]


def test_tenant_query_requires_message(test_app, client, make_user, login, monkeypatch):
    with test_app.app_context():
        tenant = Tenant(
            tenant_id="de-hh-gs-test",
            name="Testschule",
            contact_email="kontakt@example.com",
            status="pending",
        )
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    admin_id = make_user("platform@example.test", role="admin")
    sent = []
    monkeypatch.setattr(
        "app.tenant.routes.send_tenant_query_email",
        lambda *args: sent.append(args),
    )
    login(admin_id)

    client.post(
        f"/selfservice/admin/tenants/{tenant_id}/rueckfrage",
        data={"message": "  "},
        follow_redirects=True,
    )

    assert sent == []


def test_dashboard_shows_stats_without_connection_details(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("dashboard@example.test", tenant_id=tenant_id))
    response = client.get("/selfservice/dashboard")

    assert response.status_code == 200
    html = response.data.decode()
    assert "Verbindungsdaten" not in html
    assert "umweltbox/de-hh-gs-test/%topic%/%prefix%/" not in html
    assert "/selfservice/tenant/uebersicht" in html


def test_device_edit_shows_connection_details(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        account = MqttAccount(
            tenant_id=tenant_id,
            username="de-hh-gs-test.uwbox01",
            username_normalized="de-hh-gs-test.uwbox01",
            role="sensor",
        )
        db.session.add(account)
        db.session.flush()
        device = Device(
            tenant_id=tenant_id,
            device_id="uwbox01",
            device_type="tasmota",
            mqtt_account_id=account.id,
        )
        db.session.add(device)
        db.session.commit()
        device_pk = device.id
        account_id = account.id

    login(make_user("device-edit@example.test", tenant_id=tenant_id))
    response = client.get(f"/selfservice/tenant/geraete/{device_pk}/bearbeiten")

    assert response.status_code == 200
    html = response.data.decode()
    assert "Verbindungsdaten" in html
    assert "umweltbox/de-hh-gs-test/%topic%/%prefix%/" in html
    assert "de-hh-gs-test.uwbox01" in html
    assert "••••••••" in html
    assert f"/selfservice/mqtt/{account_id}/passwort" in html


def test_device_edit_without_account_hints_to_link(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        device = Device(tenant_id=tenant_id, device_id="uwbox02", device_type="tasmota")
        db.session.add(device)
        db.session.commit()
        device_pk = device.id

    login(make_user("device-edit-2@example.test", tenant_id=tenant_id))
    response = client.get(f"/selfservice/tenant/geraete/{device_pk}/bearbeiten")

    assert response.status_code == 200
    html = response.data.decode()
    assert "Verbindungsdaten" in html
    assert "Zuerst einen MQTT-Account mit diesem Gerät verknüpfen." in html


def test_members_page_shows_tenant_admin_responsibility(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("responsible@example.test", tenant_id=tenant_id))
    response = client.get(f"/selfservice/tenant/{tenant_id}/mitglieder")

    assert response.status_code == 200
    assert "verantwortlich" in response.data.decode()


def test_tenant_admin_invites_registered_account(test_app, client, make_user, login, monkeypatch):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    inviter_id = make_user("inviter@example.test", tenant_id=tenant_id)
    make_user("invitee@example.com")

    sent = []
    monkeypatch.setattr(
        "app.tenant.routes.send_tenant_invitation_email",
        lambda *args, **kwargs: sent.append((args, kwargs)),
    )

    login(inviter_id)
    response = client.post(
        f"/selfservice/tenant/{tenant_id}/mitglieder",
        data={"email": "invitee@example.com", "role": "member"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert len(sent) == 1
    with test_app.app_context():
        invitee = User.query.filter_by(email="invitee@example.com").one()
        membership = TenantMembership.query.filter_by(user_id=invitee.id, tenant_id=tenant_id).one()
        assert membership.role == "member"


def test_invite_unknown_email_is_rejected(test_app, client, make_user, login, monkeypatch):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    inviter_id = make_user("inviter@example.test", tenant_id=tenant_id)
    sent = []
    monkeypatch.setattr(
        "app.tenant.routes.send_tenant_invitation_email",
        lambda *args, **kwargs: sent.append((args, kwargs)),
    )

    login(inviter_id)
    response = client.post(
        f"/selfservice/tenant/{tenant_id}/mitglieder",
        data={"email": "unknown@example.com", "role": "member"},
        follow_redirects=True,
    )

    assert "existiert kein Konto" in response.data.decode()
    assert sent == []
    with test_app.app_context():
        assert TenantMembership.query.filter_by(tenant_id=tenant_id).count() == 1


def test_viewer_cannot_open_members_page(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    viewer_id = make_user("viewer-members@example.test", tenant_id=tenant_id)
    _set_membership_role(test_app, viewer_id, tenant_id, "viewer")
    login(viewer_id)

    assert client.get(f"/selfservice/tenant/{tenant_id}/mitglieder").status_code == 403


def _set_membership_role(test_app, user_id: int, tenant_id: int, role: str) -> None:
    with test_app.app_context():
        membership = TenantMembership.query.filter_by(user_id=user_id, tenant_id=tenant_id).one()
        membership.role = role
        db.session.commit()


def test_device_creation_auto_creates_sensor_account(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("auto-device@example.test", tenant_id=tenant_id))
    response = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={
            "device_id": "uwbox01",
            "device_type": "tasmota",
            "opendata_consent": "y",
        },
    )

    assert response.status_code == 200
    html = response.data.decode()
    assert "de-hh-gs-test.uwbox01" in html
    assert "MqttPassword" in html
    with test_app.app_context():
        device = Device.query.one()
        account = MqttAccount.query.one()
        assert device.mqtt_account_id == account.id
        assert account.username == "de-hh-gs-test.uwbox01"
        assert account.role == "sensor"
        with open(test_app.config["MOSQUITTO_ACL_FILE"], encoding="utf-8") as handle:
            acl = handle.read()
        assert "topic write umweltbox/de-hh-gs-test/uwbox01/#" in acl


def test_viewer_cannot_create_device(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    user_id = make_user("viewer@example.test", tenant_id=tenant_id)
    _set_membership_role(test_app, user_id, tenant_id, "viewer")
    login(user_id)

    response = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={"device_id": "esp-viewer", "device_type": "tasmota"},
    )

    assert response.status_code == 403
    with test_app.app_context():
        assert Device.query.count() == 0


def test_member_device_permission_follows_tenant_setting(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    user_id = make_user("member@example.test", tenant_id=tenant_id)
    _set_membership_role(test_app, user_id, tenant_id, "member")
    login(user_id)

    allowed = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={
            "device_id": "esp-member-1",
            "device_type": "tasmota",
            "opendata_consent": "y",
        },
    )
    assert allowed.status_code == 200

    with test_app.app_context():
        tenant = db.session.get(Tenant, tenant_id)
        tenant.members_can_manage_devices = False
        db.session.commit()

    denied = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={
            "device_id": "esp-member-2",
            "device_type": "tasmota",
            "opendata_consent": "y",
        },
    )
    assert denied.status_code == 403


def test_viewer_cannot_access_mqtt_management(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    user_id = make_user("viewer-mqtt@example.test", tenant_id=tenant_id)
    _set_membership_role(test_app, user_id, tenant_id, "viewer")
    login(user_id)

    response = client.get("/selfservice/mqtt/erstellen", follow_redirects=True)

    assert b"keine Berechtigung" in response.data


def test_sensor_account_uses_selected_device(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        db.session.add(Device(tenant_id=tenant_id, device_id="esp01", device_type="tasmota"))
        db.session.commit()

    login(make_user("sensor-owner@example.test", tenant_id=tenant_id))

    response = client.post(
        "/selfservice/mqtt/erstellen",
        data={
            "username": "test-sensor",
            "role": "sensor",
            "device_id": "esp01",
            "password": "sicheres-passwort",
        },
        follow_redirects=True,
    )

    assert response.status_code == 200
    with test_app.app_context():
        account = MqttAccount.query.one()
        assert account.role == "sensor"
        with open(test_app.config["MOSQUITTO_ACL_FILE"], encoding="utf-8") as handle:
            acl = handle.read()
        assert "topic write umweltbox/de-hh-gs-test/esp01/#" in acl
        assert "topic read umweltbox/de-hh-gs-test/esp01/cmnd/#" in acl
        assert "readwrite" not in acl
        assert b"umweltbox/de-hh-gs-test/esp01" in response.data


def test_sensor_account_links_device_and_rejects_second_account(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id
        db.session.add(Device(tenant_id=tenant_id, device_id="esp01", device_type="tasmota"))
        db.session.commit()

    login(make_user("link-owner@example.test", tenant_id=tenant_id))
    first = client.post(
        "/selfservice/mqtt/erstellen",
        data={
            "username": "test-sensor-link",
            "role": "sensor",
            "device_id": "esp01",
            "password": "sicheres-passwort",
        },
        follow_redirects=True,
    )
    assert first.status_code == 200

    with test_app.app_context():
        account = MqttAccount.query.one()
        assert Device.query.one().mqtt_account_id == account.id

    second = client.post(
        "/selfservice/mqtt/erstellen",
        data={
            "username": "test-sensor-second",
            "role": "sensor",
            "device_id": "esp01",
            "password": "sicheres-passwort",
        },
        follow_redirects=True,
    )
    assert second.status_code == 200
    assert "ist bereits mit einem MQTT-Account verknüpft" in second.data.decode("utf-8")
    with test_app.app_context():
        assert MqttAccount.query.count() == 1


def test_sensor_account_without_device_is_rejected(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("sensor-owner2@example.test", tenant_id=tenant_id))
    client.post(
        "/selfservice/mqtt/erstellen",
        data={
            "username": "test-sensor-2",
            "role": "sensor",
            "device_id": "",
            "password": "sicheres-passwort",
        },
    )

    with test_app.app_context():
        assert MqttAccount.query.count() == 0
