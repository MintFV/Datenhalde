import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import MqttAccount, Tenant, User


def _user(email: str) -> User:
    user = User(email=email, display_name=email.split("@")[0])
    user.set_password("password123")
    return user


def test_user_handle_is_case_insensitively_unique(test_app):
    with test_app.app_context():
        db.session.add(_user("first@example.test"))
        db.session.add(_user("second@example.test"))
        db.session.commit()

        first = User.query.filter_by(email="first@example.test").one()
        first.handle = "Peddy"
        first.handle_normalized = "peddy"
        db.session.commit()

        second = User.query.filter_by(email="second@example.test").one()
        second.handle = "peddy"
        second.handle_normalized = "peddy"
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_mqtt_username_is_case_insensitively_unique(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()

        db.session.add(
            MqttAccount(
                tenant_id=tenant.id,
                username="Peddy",
                username_normalized="peddy",
                role="admin",
            )
        )
        db.session.commit()

        db.session.add(
            MqttAccount(
                tenant_id=tenant.id,
                username="peddy",
                username_normalized="peddy",
                role="sensor",
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_mqtt_username_keeps_camel_case(test_app):
    with test_app.app_context():
        tenant = Tenant(tenant_id="de-hh-gs-test", name="Testschule")
        db.session.add(tenant)
        db.session.commit()
        db.session.add(
            MqttAccount(
                tenant_id=tenant.id,
                username="Peddy",
                username_normalized="peddy",
                role="admin",
            )
        )
        db.session.commit()

        account = MqttAccount.query.one()
        assert account.username == "Peddy"
        assert account.username_normalized == "peddy"
