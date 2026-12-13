from app.extensions import db
from app.models import Tenant


def test_tenant_member_device_permission_defaults_to_true(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()

        assert Tenant.query.one().members_can_manage_devices is True


def test_tenant_member_device_permission_can_be_disabled(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()

        tenant.members_can_manage_devices = False
        db.session.commit()

        assert Tenant.query.one().members_can_manage_devices is False
