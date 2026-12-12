# Tasks

## 1. Farbtokens und Komponenten

- [x] 1.1 In `selfservice/app/static/css/style.css` die Tokens `--mintfv-action`, `--mintfv-action-hover` und `--mintfv-focus` einführen, `--mintfv-green-light` auf einen kontrastsicheren Wert setzen und im Dark-Mode-Block Akzent, Aktion und Fokus getrennt überschreiben; Verifikation: die Tokens existieren in beiden Blöcken und der neue Kontrasttest ist grün.
- [x] 1.2 Buttons, Navbar, Badges und Outline-Hover auf die Aktions-Tokens umstellen; Verifikation: `grep` zeigt in diesen Regeln keine weiße Schrift mehr auf dem hellen Dark-Mode-Akzent.
- [x] 1.3 `.text-muted` auf `--mintfv-text-secondary`, den Auth-Kartenrahmen und das dekorative MQTT-Icon auf kontrastsichere Farben setzen; Verifikation: die gemessenen Paare liegen über 4,5:1 bzw. bei Nicht-Text über 3:1.
- [x] 1.4 Die Tasmota-Panel-Farben (`--c_btn`, `--c_btnhvr`, `--c_btnsv`, `--c_btnsvhvr`) abdunkeln; Verifikation: weiße Beschriftung erreicht auf allen vier Flächen mindestens 4,5:1.

## 2. Fokus, Struktur und Bewegung

- [x] 2.1 `:focus-visible`-Regeln mit `outline` und `outline-offset` für Links, Buttons und Formulare ergänzen; Verifikation: der Stil ist nicht von der Hintergrundfarbe abhängig.
- [x] 2.2 In `base.html` einen Skip-Link vor der Navigation einfügen und `main` mit `id="main-content"` versehen; der Skip-Link ist nur bei Fokus sichtbar; Verifikation: der Strukturtest findet Link und Ziel.
- [x] 2.3 Einen `@media (prefers-reduced-motion: reduce)`-Block ergänzen, der Übergänge und Animationen deaktiviert; Verifikation: der Block ist in der CSS-Datei vorhanden.

## 3. Dauerhafte Absicherung

- [x] 3.1 `selfservice/tests/test_accessibility.py` mit einem Kontrastrechner (WCAG-Formel), der die Tokens aus der CSS-Datei liest und die Paare für hellen und dunklen Modus prüft; Verifikation: `cd selfservice && python -m pytest tests/test_accessibility.py` ist grün und schlägt bei einem manipulierten Token fehl.
- [x] 3.2 Im selben Test die Startseite über den Testclient auf `lang="de"`, genau ein `main` und den Skip-Link prüfen; Verifikation: der Test ist grün und schlägt nach testweiser Entfernung des Skip-Links fehl.

## 4. Abschluss

- [x] 4.1 `ruff check selfservice`, `mypy --config-file selfservice/pyproject.toml selfservice` und `cd selfservice && python -m pytest` ausführen; Verifikation: alle drei Läufe sind sauber.
- [x] 4.2 `openspec validate selfservice-barrierefreiheit --strict` ausführen und die Änderung mit einer einzeiligen Zusammenfassung committen; Push erfolgt durch den Benutzer.
