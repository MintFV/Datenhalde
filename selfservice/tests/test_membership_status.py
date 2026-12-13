from app.extensions import db
from app.models import Tenant, TenantMembership, User
from app.permissions import can_view_tenant


def _tenant(test_app) -> int:
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule", status="active")
        db.session.add(tenant)
        db.session.commit()
        return int(tenant.id)


def test_only_approved_membership_grants_view(test_app):
    tenant_id = _tenant(test_app)
    with test_app.app_context():
        user = User(email="viewer@example.test", display_name="Viewer")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        tenant = db.session.get(Tenant, tenant_id)

        membership = TenantMembership(
            user_id=user.id,
            tenant_id=tenant.id,
            role="viewer",
            status="pending",
        )
        db.session.add(membership)
        db.session.commit()
        assert not can_view_tenant(user, tenant)

        membership.status = "approved"
        db.session.commit()
        assert can_view_tenant(user, tenant)

        membership.status = "rejected"
        db.session.commit()
        assert not can_view_tenant(user, tenant)


def test_viewer_can_request_membership(test_app, client, login):
    tenant_id = _tenant(test_app)
    with test_app.app_context():
        user = User(email="requester@example.test", display_name="Requester")
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        user_id = int(user.id)

    login(user_id)
    response = client.post(
        f"/selfservice/tenant/{tenant_id}/beitritt",
        follow_redirects=True,
    )

    assert response.status_code == 200
    with test_app.app_context():
        membership = TenantMembership.query.filter_by(user_id=user_id, tenant_id=tenant_id).one()
        assert membership.role == "viewer"
        assert membership.status == "pending"


def test_tenant_admin_can_change_membership_status(test_app, client, login):
    tenant_id = _tenant(test_app)
    with test_app.app_context():
        admin = User(email="admin@example.test", display_name="Admin")
        admin.set_password("password123")
        db.session.add(admin)
        db.session.commit()
        admin_id = int(admin.id)
        db.session.add(
            TenantMembership(
                user_id=admin.id,
                tenant_id=tenant_id,
                role="tenant-admin",
            )
        )
        requester = User(email="requester@example.test", display_name="Requester")
        requester.set_password("password123")
        db.session.add(requester)
        db.session.commit()
        membership = TenantMembership(
            user_id=requester.id,
            tenant_id=tenant_id,
            role="viewer",
            status="pending",
        )
        db.session.add(membership)
        db.session.commit()
        membership_id = int(membership.id)
        requester_id = int(requester.id)

    login(admin_id)
    client.post(
        f"/selfservice/tenant/{tenant_id}/mitglieder/{membership_id}/status",
        data={"status": "approved"},
    )
    with test_app.app_context():
        requester = db.session.get(User, requester_id)
        tenant = db.session.get(Tenant, tenant_id)
        assert db.session.get(TenantMembership, membership_id).status == "approved"
        assert can_view_tenant(requester, tenant)

    client.post(
        f"/selfservice/tenant/{tenant_id}/mitglieder/{membership_id}/status",
        data={"status": "rejected"},
    )
    with test_app.app_context():
        requester = db.session.get(User, requester_id)
        tenant = db.session.get(Tenant, tenant_id)
        assert db.session.get(TenantMembership, membership_id).status == "rejected"
        assert not can_view_tenant(requester, tenant)
