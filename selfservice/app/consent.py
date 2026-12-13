from datetime import UTC, datetime

OPENDATA_CONSENT_VERSION = "2026-12"
OPENDATA_CONSENT_TEXT = (
    "Ich bin damit einverstanden, dass die von mir und meinen Geräten erhobenen "
    "Messdaten gespeichert, veröffentlicht und Dritten zur Verfügung gestellt werden."
)


def consent_now() -> datetime:
    return datetime.now(UTC)
