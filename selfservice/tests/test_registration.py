import pytest

from app.auth.forms import RegistrationForm
from app.models import User


def _payload(email: str, password: str) -> dict[str, str]:
    return {
        "email": email,
        "display_name": "Test Person",
        "password": password,
        "password_confirm": password,
        "opendata_consent": "y",
    }


def test_registration_requires_opendata_consent(test_app, client):
    data = _payload("ohne-einwilligung@example.com", "sicheres-passwort")
    data.pop("opendata_consent")

    response = client.post(
        "/selfservice/registrieren",
        data=data,
        follow_redirects=True,
    )

    assert response.status_code == 200
    with test_app.app_context():
        assert User.query.count() == 0


def test_duplicate_registration_shows_form_error(test_app, client):
    data = _payload("doppel@example.com", "sicheres-passwort")
    first = client.post("/selfservice/registrieren", data=data, follow_redirects=True)
    assert first.status_code == 200

    second = client.post("/selfservice/registrieren", data=data, follow_redirects=True)
    assert second.status_code == 200
    assert b"bereits registriert" in second.data


@pytest.mark.parametrize(
    ("password", "valid"),
    [("a1234567890", False), ("a12345678901", True)],
)
def test_registration_minimum_password_length(test_app, password, valid):
    with test_app.app_context():
        form = RegistrationForm(data=_payload("laenge@example.com", password))
        assert form.validate() is valid
