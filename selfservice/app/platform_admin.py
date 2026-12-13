from .extensions import db
from .models import User


def seed_platform_admin(email: str) -> User | None:
    if not email:
        return None
    user = User.query.filter(db.func.lower(User.email) == email.strip().lower()).first()
    User.query.update({User.is_platform_admin: False})
    if user is not None:
        user.is_platform_admin = True
    db.session.commit()
    return user
