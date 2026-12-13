from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from app.mqtt.service import (
    add_acl_rules,
    create_mqtt_user,
    mqtt_username,
    provision_mqtt_account,
    topic_for,
)


def _read_acl(test_app) -> str:
    with open(test_app.config["MOSQUITTO_ACL_FILE"], encoding="utf-8") as handle:
        return handle.read()


def test_concurrent_creates_keep_all_users(test_app):
    usernames = [f"parallel{i:02d}" for i in range(24)]

    def create(username: str) -> None:
        with test_app.app_context():
            create_mqtt_user(username, "sicheres-passwort")

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(create, usernames))

    content = Path(test_app.config["MOSQUITTO_PASSWD_FILE"]).read_text(encoding="utf-8")
    lines = content.splitlines()
    for username in usernames:
        assert any(line.startswith(f"{username}:") for line in lines)
    assert len(lines) == len(usernames)


def test_admin_rules(test_app):
    with test_app.app_context():
        add_acl_rules("tenant-admin", "de-hh-gs-test", "admin")
    acl = _read_acl(test_app)
    assert "topic readwrite umweltbox/de-hh-gs-test/#" in acl
    assert "topic read $SYS/broker/version" in acl


def test_sensor_rules_are_device_scoped(test_app):
    with test_app.app_context():
        add_acl_rules("tenant-sensor", "de-hh-gs-test", "sensor", "esp01")
    acl = _read_acl(test_app)
    assert "topic write umweltbox/de-hh-gs-test/esp01/#" in acl
    assert "topic read umweltbox/de-hh-gs-test/esp01/cmnd/#" in acl
    assert "readwrite" not in acl


def test_nodered_rules_are_read_only(test_app):
    with test_app.app_context():
        add_acl_rules("tenant-nodered", "de-hh-gs-test", "nodered")
    acl = _read_acl(test_app)
    assert "topic read umweltbox/de-hh-gs-test/#" in acl
    assert "readwrite" not in acl


def test_sensor_without_device_fails_closed(test_app):
    with test_app.app_context(), pytest.raises(ValueError):
        add_acl_rules("tenant-sensor", "de-hh-gs-test", "sensor")


def test_unknown_role_fails_closed(test_app):
    with test_app.app_context(), pytest.raises(ValueError):
        add_acl_rules("tenant-unknown", "de-hh-gs-test", "unknown")


def test_provision_replaces_stale_acl(test_app):
    with test_app.app_context():
        add_acl_rules("de-hh-gs-test.esp01", "de-hh-gs-test", "admin")
        assert "readwrite" in _read_acl(test_app)
        username = provision_mqtt_account(
            password="sicheres-passwort",
            tenant_id="de-hh-gs-test",
            role="sensor",
            device_id="esp01",
        )
    assert username == "de-hh-gs-test.esp01"
    acl = _read_acl(test_app)
    assert "readwrite" not in acl
    assert "topic write umweltbox/de-hh-gs-test/esp01/#" in acl


@pytest.mark.parametrize(
    ("role", "device_id", "expected"),
    [
        ("admin", None, "de-hh-gs-test.admin"),
        ("nodered", None, "de-hh-gs-test.nodered"),
        ("sensor", "esp01", "de-hh-gs-test.esp01"),
    ],
)
def test_mqtt_username(role, device_id, expected):
    assert mqtt_username("de-hh-gs-test", role, device_id) == expected


def test_mqtt_username_fails_closed():
    with pytest.raises(ValueError):
        mqtt_username("de-hh-gs-test", "sensor")
    with pytest.raises(ValueError):
        mqtt_username("de-hh-gs-test", "unknown")


@pytest.mark.parametrize(
    ("role", "device_id", "expected"),
    [
        ("admin", None, "umweltbox/de-hh-gs-test"),
        ("nodered", None, "umweltbox/de-hh-gs-test"),
        ("sensor", "esp01", "umweltbox/de-hh-gs-test/esp01"),
    ],
)
def test_topic_for(role, device_id, expected):
    assert topic_for("de-hh-gs-test", role, device_id) == expected


def test_topic_for_fails_closed():
    with pytest.raises(ValueError):
        topic_for("de-hh-gs-test", "sensor")
    with pytest.raises(ValueError):
        topic_for("de-hh-gs-test", "unknown")
