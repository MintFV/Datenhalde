import re
from collections.abc import Iterable
from typing import Any, cast

from ..extensions import db
from ..models import Tenant, TenantMembership, User

TENANT_ID_RE = re.compile(r"^[a-z]{2}-[a-z]{2}-[a-z0-9-]+$")
HANDLE_RE = re.compile(r"^[A-Za-z0-9-]{3,40}$")


def is_valid_handle(value: str) -> bool:
    return bool(HANDLE_RE.fullmatch(value))


BUNDESLAENDER = [
    ("bw", "Baden-Württemberg"),
    ("by", "Bayern"),
    ("be", "Berlin"),
    ("bb", "Brandenburg"),
    ("hb", "Bremen"),
    ("hh", "Hamburg"),
    ("he", "Hessen"),
    ("mv", "Mecklenburg-Vorpommern"),
    ("ni", "Niedersachsen"),
    ("nrw", "Nordrhein-Westfalen"),
    ("rp", "Rheinland-Pfalz"),
    ("sl", "Saarland"),
    ("sn", "Sachsen"),
    ("st", "Sachsen-Anhalt"),
    ("sh", "Schleswig-Holstein"),
    ("th", "Thüringen"),
]

SCHOOL_TYPES = [
    ("gs", "Grundschule"),
    ("gym", "Gymnasium"),
    ("rs", "Realschule"),
    ("ag", "Arbeitsgruppe"),
    ("privat", "Privatperson"),
]


def normalize_tenant_id(value: str) -> str:
    return value.strip().lower()


def is_valid_tenant_id(value: str) -> bool:
    return bool(TENANT_ID_RE.fullmatch(normalize_tenant_id(value)))


UMLAUT_TRANSLATION = str.maketrans(
    {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "ß": "ss",
    }
)


def slugify_component(value: str, max_length: int = 40) -> str:
    transliterated = value.lower().translate(UMLAUT_TRANSLATION)
    slug = re.sub(r"[^a-z0-9]+", "-", transliterated).strip("-")[:max_length]
    return slug or "tenant"


def request_membership(tenant: Tenant, user: User) -> str:
    membership = TenantMembership.query.filter_by(
        user_id=user.id,
        tenant_id=tenant.id,
    ).first()
    if membership is None:
        db.session.add(
            cast(Any, TenantMembership)(
                user_id=user.id,
                tenant_id=tenant.id,
                role="viewer",
                status="pending",
            )
        )
        db.session.commit()
        return "requested"
    if membership.status == "approved":
        return "already_member"
    if membership.status == "pending":
        return "already_pending"
    membership.status = "pending"
    db.session.commit()
    return "requested"


def find_user_by_email(email: str) -> User | None:
    return User.query.filter(db.func.lower(User.email) == email.strip().lower()).first()


def invite_member(
    tenant: Tenant,
    email: str,
    role: str,
) -> tuple[TenantMembership | None, str]:
    if role not in ("tenant-admin", "member", "viewer"):
        raise ValueError(f"Unbekannte Tenant-Rolle: {role}")

    user = find_user_by_email(email)
    if user is None:
        return None, "no_account"

    existing = TenantMembership.query.filter_by(
        user_id=user.id,
        tenant_id=tenant.id,
    ).first()
    if existing is not None:
        return None, "already_member"

    membership = cast(Any, TenantMembership)(
        user_id=user.id,
        tenant_id=tenant.id,
        role=role,
    )
    db.session.add(membership)
    db.session.commit()
    return membership, "ok"


def ensure_membership(
    user: User,
    tenant: Tenant,
    role: str = "tenant-admin",
) -> TenantMembership:
    membership = TenantMembership.query.filter_by(
        user_id=user.id,
        tenant_id=tenant.id,
    ).first()
    if membership is None:
        membership = cast(Any, TenantMembership)(
            user_id=user.id,
            tenant_id=tenant.id,
            role=role,
        )
        db.session.add(membership)
    return membership


def generate_tenant_id(
    name: str,
    bundesland: str,
    school_type: str,
    existing: Iterable[str],
    city: str = "",
) -> str:
    slug = slugify_component(name)
    base = f"de-{bundesland}-{school_type}-{slug}"
    taken = {normalize_tenant_id(value) for value in existing}
    if base not in taken:
        return base
    city_slug = slugify_component(city, 30) if city else ""
    if city_slug:
        base = f"de-{bundesland}-{city_slug}-{school_type}-{slug}"
        if base not in taken:
            return base
    candidate = base
    suffix = 2
    while candidate in taken:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate
