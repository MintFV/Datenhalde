from app.tenant.service import (
    generate_tenant_id,
    is_valid_tenant_id,
    normalize_tenant_id,
    slugify_component,
)


def test_primary_schema_without_city():
    assert (
        generate_tenant_id("Gymnasium Max Planck", "by", "gym", [])
        == "de-by-gym-gymnasium-max-planck"
    )


def test_collision_uses_city():
    existing = ["de-by-gym-gymnasium-max-planck"]

    assert (
        generate_tenant_id(
            "Gymnasium Max Planck",
            "by",
            "gym",
            existing,
            city="München",
        )
        == "de-by-muenchen-gym-gymnasium-max-planck"
    )


def test_collision_without_city_uses_suffix():
    existing = ["de-hh-gs-altona"]

    assert generate_tenant_id("Altona", "hh", "gs", existing) == "de-hh-gs-altona-2"


def test_existing_id_remains_unchanged():
    existing = ["de-hh-gs-altona"]

    generated = generate_tenant_id("Altona", "hh", "gs", existing, city="Hamburg")

    assert generated != "de-hh-gs-altona"
    assert existing == ["de-hh-gs-altona"]


def test_tenant_id_validation_and_normalization():
    assert is_valid_tenant_id("de-hh-gs-altona")
    assert is_valid_tenant_id(" DE-HH-GS-Altona ")
    assert not is_valid_tenant_id("de-hh-gs-altöna")
    assert not is_valid_tenant_id("de-hh-gs-alt na")
    assert normalize_tenant_id(" DE-HH-GS-Altona ") == "de-hh-gs-altona"


def test_slugify_handles_uppercase_umlauts_and_specials():
    assert slugify_component("Gymnasium Max-Planck!") == "gymnasium-max-planck"
    assert slugify_component("Größe & Maß") == "groesse-mass"
    assert slugify_component("!!!") == "tenant"
