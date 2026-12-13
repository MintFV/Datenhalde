from datetime import UTC, datetime

from app.extensions import db
from app.models import Device, Tenant, User


def test_user_stores_consent_metadata(test_app):
    with test_app.app_context():
        user = User(email="consent@example.test", display_name="Consent")
        user.set_password("password123")
        user.opendata_consent_at = datetime(2026, 12, 13, tzinfo=UTC)
        user.opendata_consent_version = "2026-12"
        db.session.add(user)
        db.session.commit()

        stored = User.query.filter_by(email="consent@example.test").one()
        assert stored.opendata_consent_at is not None
        assert stored.opendata_consent_version == "2026-12"


def test_device_stores_consent_metadata(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()

        device = Device(
            tenant_id=tenant.id,
            device_id="esp01",
            device_type="tasmota",
            opendata_consent_at=datetime(2026, 12, 13, tzinfo=UTC),
            opendata_consent_version="2026-12",
        )
        db.session.add(device)
        db.session.commit()

        stored = Device.query.one()
        assert stored.opendata_consent_at is not None
        assert stored.opendata_consent_version == "2026-12"
