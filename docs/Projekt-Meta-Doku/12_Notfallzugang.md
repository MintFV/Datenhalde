# Notfallzugang – CLI und Datenbank

Dieser Weg ist für Fälle gedacht, in denen die WebUI nicht mehr genügt: Der
Plattform-Admin ist ausgesperrt, ein Konto muss wiederhergestellt werden oder
eine Rolle ist falsch gesetzt. Er wird lokal auf dem Server ausgeführt.

> Sicherheitshinweis: Passwörter nicht in die Shell-History schreiben, sondern
> interaktiv abfragen. Nach jeder Änderung prüfen, wer Plattform-Admin ist.

## Voraussetzungen

- Shell-Zugang als `peddy` auf `mintfv.peddy.net`
- Checkout unter `/home/peddy/mintfv`
- Laufender Selfservice-Container

```bash
cd /home/peddy/mintfv
docker compose ps selfservice
```

## Plattform-Admin setzen oder prüfen

Das Flag wird beim Containerstart aus `PLATFORM_ADMIN_EMAIL` gesetzt:

```bash
docker compose exec selfservice flask --app 'app:create_app()' seed-platform-admin
```

Direkt in der Datenbank prüfen:

```bash
docker compose exec selfservice \
  sqlite3 /app/data/selfservice.db \
  "SELECT email, is_platform_admin FROM users ORDER BY id;"
```

Notfalls das Flag manuell setzen (genau ein Konto):

```bash
docker compose exec selfservice \
  sqlite3 /app/data/selfservice.db \
  "UPDATE users SET is_platform_admin = CASE WHEN email = 'peddy@gmx.net' THEN 1 ELSE 0 END;"
```

## Passwort eines Kontos zurücksetzen

```bash
docker compose exec selfservice flask --app 'app:create_app()' shell
```

```python
from app.extensions import db
from app.models import User

user = User.query.filter_by(email="peddy@gmx.net").one()
user.set_password(input("Neues Passwort: "))
db.session.commit()
print(user.email, user.is_platform_admin)
```

## Tenant-Mitgliedschaft reparieren

```python
from app.extensions import db
from app.models import Tenant, TenantMembership, User

user = User.query.filter_by(email="peddy@gmx.net").one()
tenant = Tenant.query.filter_by(tenant_id="de-hh-mintfv").one()
membership = TenantMembership.query.filter_by(user_id=user.id, tenant_id=tenant.id).first() or TenantMembership(user_id=user.id, tenant_id=tenant.id)
db.session.add(membership)
membership.role = "tenant-admin"
membership.status = "approved"
db.session.commit()
```

## Grafana-Admin zurücksetzen

Falls der Grafana-Login verloren ist:

```bash
docker compose exec grafana \
  grafana cli admin reset-admin-password
```

## Abhilfe bei gesperrter WebUI

- **Tenant nicht sichtbar:** `tenant.status` prüfen (`active`/`pending`/`suspended`).
- **Beitritt hängt:** Membership-Status in der DB auf `approved` setzen.
- **Nach Änderungen:** Selfservice neu starten bzw. nginx-Reload, dann
  `https://mintfv.peddy.net/selfservice/health` prüfen.
