from .models import Tenant, TenantMembership, User


def get_membership(user: User, tenant: Tenant) -> TenantMembership | None:
    if user.id is None or tenant.id is None:
        return None
    return TenantMembership.query.filter_by(
        user_id=user.id,
        tenant_id=tenant.id,
    ).first()


def has_tenant_role(user: User, tenant: Tenant, *roles: str) -> bool:
    membership = get_membership(user, tenant)
    return membership is not None and membership.status == "approved" and membership.role in roles


def can_view_tenant(user: User, tenant: Tenant) -> bool:
    if user.is_platform_admin:
        return True
    return has_tenant_role(user, tenant, "tenant-admin", "member", "viewer")


def can_manage_tenant(user: User, tenant: Tenant) -> bool:
    if user.is_platform_admin:
        return True
    return has_tenant_role(user, tenant, "tenant-admin")


def can_manage_members(user: User, tenant: Tenant) -> bool:
    return can_manage_tenant(user, tenant)


def can_manage_devices(user: User, tenant: Tenant) -> bool:
    if user.is_platform_admin or has_tenant_role(user, tenant, "tenant-admin"):
        return True
    if has_tenant_role(user, tenant, "member"):
        return bool(tenant.members_can_manage_devices)
    return False
