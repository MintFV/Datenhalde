import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Tenant, TenantMembership, User


def _user(email: str) -> User:
    user = User(email=email, display_name=email.split("@")[0])
    user.set_password("password123")
    return user


def test_membership_is_unique_per_user_and_tenant(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        user = _user("member@example.test")
        db.session.add_all([tenant, user])
        db.session.commit()

        db.session.add(TenantMembership(user_id=user.id, tenant_id=tenant.id, role="tenant-admin"))
        db.session.commit()

        db.session.add(TenantMembership(user_id=user.id, tenant_id=tenant.id, role="viewer"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_membership_relationships_and_roles(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        user = _user("member@example.test")
        db.session.add_all([tenant, user])
        db.session.commit()

        membership = TenantMembership(user=user, tenant=tenant, role="member")
        db.session.add(membership)
        db.session.commit()

        assert [entry.role for entry in user.memberships] == ["member"]
        assert [entry.role for entry in tenant.memberships] == ["member"]
        assert membership.user_id == user.id
        assert membership.tenant_id == tenant.id


def test_deleting_tenant_removes_memberships(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        user = _user("member@example.test")
        db.session.add_all([tenant, user])
        db.session.commit()
        db.session.add(TenantMembership(user_id=user.id, tenant_id=tenant.id, role="viewer"))
        db.session.commit()

        db.session.delete(tenant)
        db.session.commit()

        assert TenantMembership.query.count() == 0
