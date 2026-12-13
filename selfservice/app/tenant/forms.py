from flask_wtf import FlaskForm
from wtforms import FloatField, SelectField, StringField, SubmitField
from wtforms.fields import BooleanField
from wtforms.validators import DataRequired, Email, Length, Optional, Regexp

from .service import BUNDESLAENDER, SCHOOL_TYPES


class TenantRequestForm(FlaskForm):
    name = StringField(
        "Name der Schule / Organisation",
        validators=[DataRequired("Name ist erforderlich."), Length(max=200)],
    )
    school_type = SelectField(
        "Schultyp",
        choices=SCHOOL_TYPES,
        validators=[DataRequired()],
    )
    bundesland = SelectField(
        "Bundesland",
        choices=BUNDESLAENDER,
        validators=[DataRequired()],
    )
    city = StringField("Ort", validators=[Optional(), Length(max=100)])
    contact_email = StringField(
        "Kontakt-E-Mail",
        validators=[Optional(), Email(), Length(max=255)],
    )
    lat = FloatField("Breitengrad", validators=[Optional()])
    lon = FloatField("Längengrad", validators=[Optional()])
    submit = SubmitField("Tenant beantragen")


class PrivateTenantForm(FlaskForm):
    name = StringField(
        "Tenant-Name (Grafana)",
        validators=[Optional(), Length(max=200)],
    )
    bundesland = SelectField(
        "Bundesland",
        choices=BUNDESLAENDER,
        validators=[DataRequired()],
    )
    city = StringField("Ort", validators=[Optional(), Length(max=100)])
    identifier_choice = SelectField(
        "Tenant-ID bilden aus",
        choices=[
            ("handle", "Username"),
            ("email", "E-Mail-Adresse"),
        ],
        default="handle",
        validators=[DataRequired()],
    )
    handle = StringField(
        "Username",
        validators=[
            Optional(),
            Length(min=3, max=40),
            Regexp(
                r"^[A-Za-z0-9-]+$",
                message="Nur Buchstaben, Zahlen und Bindestriche erlaubt.",
            ),
        ],
    )
    confirm_public = BooleanField(
        "Ich habe verstanden, dass die Tenant-ID dauerhaft öffentlich sichtbar ist."
    )
    submit_preview = SubmitField("Vorschau anzeigen")
    submit_create = SubmitField("Tenant anlegen")


class TenantSettingsForm(FlaskForm):
    name = StringField(
        "Name",
        validators=[DataRequired("Name ist erforderlich."), Length(max=200)],
    )
    city = StringField("Ort", validators=[Optional(), Length(max=100)])
    contact_email = StringField(
        "Kontakt-E-Mail",
        validators=[Optional(), Email(), Length(max=255)],
    )
    members_can_manage_devices = BooleanField("Member dürfen Geräte und MQTT-Accounts verwalten")
    submit = SubmitField("Speichern")


class InviteMemberForm(FlaskForm):
    email = StringField(
        "E-Mail-Adresse",
        validators=[DataRequired("E-Mail-Adresse ist erforderlich."), Email(), Length(max=255)],
    )
    role = SelectField(
        "Rolle",
        choices=[
            ("member", "Member"),
            ("tenant-admin", "Tenant-Admin"),
            ("viewer", "Viewer"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("Einladen")


class DeviceForm(FlaskForm):
    device_id = StringField(
        "Geräte-ID",
        validators=[
            DataRequired("Geräte-ID ist erforderlich."),
            Length(min=2, max=100),
            Regexp(
                r"^[a-z0-9-]+$",
                message="Nur Kleinbuchstaben, Zahlen und Bindestriche erlaubt.",
            ),
        ],
    )
    device_type = SelectField(
        "Gerätetyp",
        choices=[
            ("tasmota", "Tasmota (ESP8266/ESP32)"),
            ("rpi", "Raspberry Pi"),
            ("telegraf", "Telegraf / Computer"),
        ],
        validators=[DataRequired()],
    )
    description = StringField(
        "Beschreibung",
        validators=[Optional(), Length(max=200)],
    )
    opendata_consent = BooleanField("Open-Data-Einwilligung")
    submit = SubmitField("Speichern")


class DeviceLinkForm(DeviceForm):
    mqtt_account_id = SelectField(
        "MQTT-Account",
        choices=[("", "— keiner —")],
        validators=[Optional()],
    )
