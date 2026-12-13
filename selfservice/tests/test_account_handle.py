from app.extensions import db
from app.models import User


def _set_handle(test_app, user_id: int, handle: str) -> None:
    with test_app.app_context():
        user = db.session.get(User, user_id)
        user.handle = handle
        user.handle_normalized = handle.lower()
        db.session.commit()


def test_handle_can_be_set(test_app, client, make_user, login):
    user_id = make_user("konto@example.com")
    login(user_id)

    response = client.post(
        "/selfservice/konto",
        data={"handle": "MaxMustermann"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Username erfolgreich gesetzt." in response.data.decode()
    with test_app.app_context():
        user = db.session.get(User, user_id)
        assert user.handle == "MaxMustermann"
        assert user.handle_normalized == "maxmustermann"


def test_handle_field_is_readonly_after_setting(test_app, client, make_user, login):
    user_id = make_user("gesetzt@example.com")
    _set_handle(test_app, user_id, "Peddy")
    login(user_id)

    response = client.get("/selfservice/konto")
    html = response.data.decode()

    assert 'value="Peddy"' in html
    assert "readonly" in html
    assert 'name="handle"' not in html


def test_duplicate_handle_in_other_case_is_rejected(test_app, client, make_user, login):
    existing_id = make_user("existing@example.com")
    _set_handle(test_app, existing_id, "Peddy")
    user_id = make_user("zweiter@example.com")
    login(user_id)

    response = client.post(
        "/selfservice/konto",
        data={"handle": "pEdDy"},
        follow_redirects=True,
    )

    assert "Dieser Username ist bereits vergeben." in response.data.decode()
    with test_app.app_context():
        user = db.session.get(User, user_id)
        assert user.handle is None
        assert user.handle_normalized is None


def test_invalid_handle_characters_are_rejected(test_app, client, make_user, login):
    user_id = make_user("ungueltig@example.com")
    login(user_id)

    response = client.post(
        "/selfservice/konto",
        data={"handle": "Max Muster!"},
        follow_redirects=True,
    )

    assert "Nur Buchstaben, Zahlen und Bindestriche erlaubt." in response.data.decode()
    with test_app.app_context():
        user = db.session.get(User, user_id)
        assert user.handle is None
        assert user.handle_normalized is None
