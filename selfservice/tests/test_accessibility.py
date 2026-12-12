import re
from pathlib import Path

CSS_PATH = Path(__file__).resolve().parent.parent / "app" / "static" / "css" / "style.css"

TOKEN_RE = re.compile(r"(--[a-zA-Z0-9_-]+):\s*(#[0-9a-fA-F]{6})")


def _relative_luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(foreground: str, background: str) -> float:
    lighter, darker = sorted(
        (_relative_luminance(foreground), _relative_luminance(background)),
        reverse=True,
    )
    return (lighter + 0.05) / (darker + 0.05)


def _block(pattern: str) -> str:
    match = re.search(pattern, CSS_PATH.read_text(encoding="utf-8"), re.S)
    assert match is not None, f"CSS-Block nicht gefunden: {pattern}"
    return match.group(1)


def _tokens(pattern: str) -> dict[str, str]:
    return {
        name[2:].removeprefix("mintfv-"): value for name, value in TOKEN_RE.findall(_block(pattern))
    }


def _light_tokens() -> dict[str, str]:
    return _tokens(r":root\s*\{(.*?)\}")


def _dark_tokens() -> dict[str, str]:
    return _tokens(r"@media \(prefers-color-scheme: dark\)\s*\{.*?:root\s*\{(.*?)\}")


def _resolve(value: str, tokens: dict[str, str]) -> str:
    return value if value.startswith("#") else tokens[value]


def _assert_pairs(tokens: dict[str, str], pairs: list[tuple[str, str, float]]) -> None:
    failures = []
    for foreground, background, minimum in pairs:
        ratio = contrast_ratio(_resolve(foreground, tokens), _resolve(background, tokens))
        if ratio < minimum:
            failures.append(f"{foreground} auf {background}: {ratio:.2f}:1 < {minimum}:1")
    assert not failures, "; ".join(failures)


TEXT_PAIRS = [
    ("text", "bg", 4.5),
    ("text", "surface", 4.5),
    ("text-secondary", "bg", 4.5),
    ("text-secondary", "surface", 4.5),
    ("green", "surface", 4.5),
    ("green", "bg", 4.5),
    ("#ffffff", "action", 4.5),
    ("#ffffff", "action-hover", 4.5),
    ("focus", "bg", 3.0),
]


def test_light_mode_contrast():
    _assert_pairs(_light_tokens(), TEXT_PAIRS)


def test_dark_mode_contrast():
    dark = _dark_tokens()
    _assert_pairs(
        dark,
        TEXT_PAIRS
        + [
            ("green-light", "green-bg", 4.5),
            ("surface", "green-light", 4.5),
        ],
    )


def test_table_header_contrast():
    for tokens in (_light_tokens(), _dark_tokens()):
        _assert_pairs(tokens, [("green-dark", "green-bg", 4.5)])


def test_tasmota_panel_uses_original_colors():
    tokens = _tokens(r"\.tasmota-panel\s*\{(.*?)\}")
    assert tokens == {
        "c_frm": "#4f4f4f",
        "c_ttl": "#eaeaea",
        "c_btn": "#1fa3ec",
        "c_btntxt": "#faffff",
        "c_btnhvr": "#0e70a4",
        "c_btnsv": "#47c266",
        "c_btnsvhvr": "#5aaf6f",
        "c_in": "#dddddd",
        "c_intxt": "#000000",
    }


def test_landing_page_structure(client):
    response = client.get("/selfservice/", follow_redirects=True)
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert '<html lang="de">' in html
    assert html.count("<main") == 1
    assert 'id="main-content"' in html
    assert 'class="skip-link" href="#main-content"' in html


def test_frontend_assets_are_self_hosted(client):
    response = client.get("/selfservice/", follow_redirects=True)
    html = response.get_data(as_text=True)

    assert "cdn.jsdelivr.net" not in html
    for asset in (
        "vendor/bootstrap/css/bootstrap.min.css",
        "vendor/bootstrap-icons/bootstrap-icons.min.css",
        "vendor/bootstrap/js/bootstrap.bundle.min.js",
    ):
        assert f"/selfservice/static/{asset}" in html
        assert client.get(f"/selfservice/static/{asset}").status_code == 200

    static_dir = Path(__file__).resolve().parent.parent / "app" / "static"
    assert (static_dir / "vendor/bootstrap-icons/fonts/bootstrap-icons.woff2").is_file()
