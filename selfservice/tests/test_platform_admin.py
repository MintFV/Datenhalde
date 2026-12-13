from app.extensions import db
from app.models import User
from app.platform_admin import seed_platform_admin


def test_seed_sets_only_configured_account(test_app, make_user):
    configured = make_user("Admin@Example.test")
    other = make_user("other@example.test")

    with test_app.app_context():
        seed_platform_admin("admin@example.test")

        assert db.session.get(User, configured).is_platform_admin is True
        assert db.session.get(User, other).is_platform_admin is False


def test_seed_is_idempotent_and_moves_flag(test_app, make_user):
    first = make_user("first@example.test")
    second = make_user("second@example.test")

    with test_app.app_context():
        seed_platform_admin("first@example.test")
        seed_platform_admin("first@example.test")
        assert User.query.filter_by(is_platform_admin=True).count() == 1

        seed_platform_admin("second@example.test")
        assert db.session.get(User, first).is_platform_admin is False
        assert db.session.get(User, second).is_platform_admin is True


def test_seed_without_matching_user_clears_flag(test_app, make_user):
    user_id = make_user("user@example.test")

    with test_app.app_context():
        seed_platform_admin("user@example.test")
        seed_platform_admin("missing@example.test")

        assert db.session.get(User, user_id).is_platform_admin is False
