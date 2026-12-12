# Design

## Context

Siehe `proposal.md`. Die nginx-Konfiguration setzt für den Selfservice die Basis-CSP aus `nginx/conf.d/00-security-maps.conf`: `style-src 'self'; script-src 'self'`. Die Templates luden Bootstrap und Icons bisher von `cdn.jsdelivr.net`, weshalb der Browser diese Ressourcen blockiert. Im Screenshot der Anmeldeseite fehlen dadurch die Bootstrap-Farben: Der Navbar-Brand erscheint als Standard-Link blau (`#0000ee`, 1,19:1 auf `#1b5e20`) und der Primärbutton schwarz (2,67:1).

## Goals / Non-Goals

**Goals:**

- Frontend-Abhängigkeiten ohne externe Netzwerkzugriffe ausliefern.
- Die bestehende strikte CSP unverändert lassen.
- Den Kontrast der Kernkomponenten unabhängig vom Bootstrap-CSS absichern.
- Einen Rückfall auf CDN-Referenzen automatisiert verhindern.

**Non-Goals:**

- Keine Änderung an nginx, CSP oder Proxy-Regeln.
- Keine Aktualisierung der Bootstrap-Version; es bleibt 5.3.3 bzw. Icons 1.11.3.
- Kein Redesign der Seite.

## Decisions

**1. Self-Hosting statt CSP-Ausnahme.** Die Dateien werden unter `selfservice/app/static/vendor/` eingecheckt. Alternative: `cdn.jsdelivr.net` in der CSP für `/selfservice/` freigeben – verworfen, weil das die strikte Policy schwächt, eine externe Verfügbarkeitsabhängigkeit einführt und Dritte Zugriff auf den Auslieferungspfad bekämen.

**2. Versionierte Vendor-Pfade.** Die Ablage folgt dem Muster `vendor/bootstrap/{css,js}` und `vendor/bootstrap-icons/{,fonts}`. Alternative: Dateien direkt in `static/css` mischen – verworfen, weil Herkunft und Version sonst nicht erkennbar sind.

**3. Explizite Fallback-Farben.** `.navbar-brand`, `.navbar .nav-link` und `.btn-primary` setzen `color: #fff` selbst. Alternative: ausschließlich auf Bootstrap verlassen – verworfen, weil genau dessen Fehlen den Fehler ausgelöst hat.

**4. Test über den Flask-Testclient.** Der Test ruft die Anmeldeseite ab und prüft HTML sowie Static-Routen. Alternative: Browserbasierter Check – verworfen, weil dafür der Compose-Stack nötig wäre und der Testclient die Same-Origin-Auslieferung bereits abdeckt.
