import pytest

from app.extensions import db
from app.models import Tenant, TenantMembership, User
from app.permissions import (
    can_manage_devices,
    can_manage_members,
    can_manage_tenant,
    can_view_tenant,
)


@pytest.fixture()
def tenant(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()
        return tenant.id


def _user_with_role(test_app, email: str, tenant_id: int, role: str) -> int:
    with test_app.app_context():
        user = User(email=email, display_name=email.split("@")[0])
        user.set_password("password123")
        db.session.add(user)
        db.session.flush()
        db.session.add(TenantMembership(user_id=user.id, tenant_id=tenant_id, role=role))
        db.session.commit()
        return int(user.id)


def test_roles_have_expected_permissions(test_app, tenant):
    admin = _user_with_role(test_app, "admin@example.test", tenant, "tenant-admin")
    member = _user_with_role(test_app, "member@example.test", tenant, "member")
    viewer = _user_with_role(test_app, "viewer@example.test", tenant, "viewer")

    with test_app.app_context():
        from app.extensions import db as session_db

        target = session_db.session.get(Tenant, tenant)
        stranger = User(email="stranger@example.test", display_name="Stranger")
        stranger.set_password("password123")
        session_db.session.add(stranger)
        session_db.session.commit()

        admin_user = session_db.session.get(User, admin)
        member_user = session_db.session.get(User, member)
        viewer_user = session_db.session.get(User, viewer)
        stranger_user = stranger

        assert can_manage_tenant(admin_user, target)
        assert can_manage_members(admin_user, target)
        assert can_manage_devices(admin_user, target)

        assert not can_manage_tenant(member_user, target)
        assert can_manage_devices(member_user, target)
        assert can_view_tenant(member_user, target)

        assert not can_manage_devices(viewer_user, target)
        assert can_view_tenant(viewer_user, target)

        assert not can_view_tenant(stranger_user, target)


def test_member_device_permission_follows_tenant_setting(test_app, tenant):
    member = _user_with_role(test_app, "member@example.test", tenant, "member")

    with test_app.app_context():
        from app.extensions import db as session_db

        target = session_db.session.get(Tenant, tenant)
        member_user = session_db.session.get(User, member)

        target.members_can_manage_devices = False
        session_db.session.commit()
        assert not can_manage_devices(member_user, target)

        target.members_can_manage_devices = True
        session_db.session.commit()
        assert can_manage_devices(member_user, target)


def test_platform_admin_can_manage_every_tenant(test_app, tenant):
    with test_app.app_context():
        from app.extensions import db as session_db

        admin = User(email="platform@example.test", display_name="Platform")
        admin.set_password("password123")
        admin.is_platform_admin = True
        session_db.session.add(admin)
        session_db.session.commit()

        target = session_db.session.get(Tenant, tenant)
        assert can_view_tenant(admin, target)
        assert can_manage_tenant(admin, target)
        assert can_manage_devices(admin, target)
