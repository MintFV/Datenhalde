import pytest

from app.extensions import db
from app.models import User


def _verified_user(test_app, email: str) -> int:
    with test_app.app_context():
        user = User(email=email, display_name="test", email_verified=True)
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        return int(user.id)


def test_login_rejects_external_next(test_app, client):
    _verified_user(test_app, "redirect@example.com")
    response = client.post(
        "/selfservice/anmelden?next=//evil.com",
        data={"email": "redirect@example.com", "password": "password123"},
    )
    assert response.status_code == 302
    assert "evil.com" not in response.headers["Location"]


@pytest.mark.parametrize(
    "target",
    ["//evil.com", "/\\evil.com", "https://evil.com", "\\\\evil.com", "evil.com"],
)
def test_login_rejects_unsafe_next(test_app, client, target):
    _verified_user(test_app, "unsafe@example.com")
    response = client.post(
        "/selfservice/anmelden",
        query_string={"next": target},
        data={"email": "unsafe@example.com", "password": "password123"},
    )
    assert response.status_code == 302
    assert "evil.com" not in response.headers["Location"]


def test_login_allows_local_next(test_app, client):
    _verified_user(test_app, "local@example.com")
    response = client.post(
        "/selfservice/anmelden?next=/selfservice/mqtt/",
        data={"email": "local@example.com", "password": "password123"},
    )
    assert response.status_code == 302
    assert "/selfservice/mqtt/" in response.headers["Location"]
