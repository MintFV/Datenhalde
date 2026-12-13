import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Device, Tenant


def test_device_id_is_unique_per_tenant(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()

        db.session.add(Device(tenant_id=tenant.id, device_id="esp01", device_type="tasmota"))
        db.session.commit()

        db.session.add(Device(tenant_id=tenant.id, device_id="esp01", device_type="rpi"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_same_device_id_is_allowed_in_two_tenants(test_app):
    with test_app.app_context():
        first = Tenant(tenant_id="de-hh-gs-first", name="Erste Schule")
        second = Tenant(tenant_id="de-hh-gs-second", name="Zweite Schule")
        db.session.add_all([first, second])
        db.session.commit()

        db.session.add_all(
            [
                Device(tenant_id=first.id, device_id="esp01", device_type="tasmota"),
                Device(tenant_id=second.id, device_id="esp01", device_type="tasmota"),
            ]
        )
        db.session.commit()

        assert Device.query.filter_by(device_id="esp01").count() == 2
