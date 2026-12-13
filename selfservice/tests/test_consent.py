import json

from app.auth.disposable import is_disposable_email, load_disposable_domains
from app.extensions import db
from app.models import Device, Tenant, User


def _registration(email: str) -> dict[str, str]:
    return {
        "email": email,
        "display_name": "Test Person",
        "password": "sicheres-passwort",
        "password_confirm": "sicheres-passwort",
        "opendata_consent": "y",
    }


def test_registration_stores_consent_metadata(test_app, client):
    client.post(
        "/selfservice/registrieren",
        data=_registration("consent@example.com"),
        follow_redirects=True,
    )

    with test_app.app_context():
        user = User.query.filter_by(email="consent@example.com").one()
        assert user.opendata_consent_at is not None
        assert user.opendata_consent_version == "2026-12"


def test_device_creation_requires_consent(test_app, client, make_user, login):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        tenant_id = tenant.id

    login(make_user("device-admin@example.com", tenant_id=tenant_id))

    without_consent = client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={"device_id": "esp-ohne", "device_type": "tasmota"},
        follow_redirects=True,
    )
    assert without_consent.status_code == 200
    with test_app.app_context():
        assert Device.query.count() == 0

    client.post(
        f"/selfservice/tenant/{tenant_id}/geraete/neu",
        data={
            "device_id": "esp-mit",
            "device_type": "tasmota",
            "opendata_consent": "y",
        },
        follow_redirects=True,
    )
    with test_app.app_context():
        device = Device.query.one()
        assert device.device_id == "esp-mit"
        assert device.opendata_consent_at is not None
        assert device.opendata_consent_version == "2026-12"


def test_disposable_domain_list_has_metadata(test_app):
    with test_app.app_context():
        entries = load_disposable_domains()

    assert entries
    for entry in entries:
        assert {"domain", "first_seen", "updated", "source"} <= set(entry)


def test_disposable_check_matches_domain_and_subdomain(test_app):
    with test_app.app_context():
        assert is_disposable_email("user@mailinator.com")
        assert is_disposable_email("user@sub.mailinator.com")
        assert not is_disposable_email("user@example.com")


def test_registration_rejects_disposable_email(test_app, client):
    response = client.post(
        "/selfservice/registrieren",
        data=_registration("user@mailinator.com"),
        follow_redirects=True,
    )

    assert "Wegwerf-E-Mail-Adressen sind nicht erlaubt." in response.data.decode()
    with test_app.app_context():
        assert User.query.count() == 0


def test_domain_list_is_configurable(test_app, tmp_path):
    path = tmp_path / "domains.json"
    path.write_text(
        json.dumps(
            {
                "domains": [
                    {
                        "domain": "blocked.test",
                        "first_seen": "2026-12-13",
                        "updated": "2026-12-13",
                        "source": "test",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    test_app.config["DISPOSABLE_EMAIL_DOMAINS_FILE"] = str(path)

    with test_app.app_context():
        assert is_disposable_email("user@blocked.test")
        assert not is_disposable_email("user@mailinator.com")
