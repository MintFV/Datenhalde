# Tenant-Admin – Rolle und Verantwortung

Der Tenant-Admin ist die zentrale Rolle innerhalb eines Tenants. Er wird beim
Anlegen eines Tenants automatisch gesetzt und kann weitere Personen einladen.

## Verantwortung

Der Tenant-Admin ist für seinen Tenant vollständig verantwortlich für:

- **Mitglieder:** Einladungen, Rollenvergabe und die Status von
  Beitrittsanfragen (`pending`, `approved`, `rejected`).
- **Geräte:** Anlegen, Ändern, Löschen und Verknüpfen mit MQTT-Accounts.
- **MQTT-Accounts:** Zugänge für Geräte und Rollen sowie deren Passwörter.
- **Grafana:** Zugang zum Tenant-Bereich, Passwort-Reset und die dort
  erstellten Dashboards.
- **Daten:** Erhebung und Open-Data-Veröffentlichung im Rahmen der
  Einwilligungen von Nutzern und Geräten.

Diese Verantwortung wird ihm auch in der WebUI angezeigt (Seite „Mitglieder“).

## Grenzen

Der Tenant-Admin kann **nicht**:

- die Tenant-ID ändern (sie ist unveränderlich),
- auf fremde Tenants zugreifen,
- den Plattform-Admin ersetzen oder einen zweiten anlegen,
- globale Einstellungen des Systems ändern.

## Rollen im Tenant

| Rolle | Rechte |
|---|---|
| `tenant-admin` | vollständige Verwaltung von Tenant, Mitgliedern, Geräten und MQTT-Accounts |
| `member` | Geräte und MQTT-Accounts, wenn der Tenant es erlaubt; sonst lesend |
| `viewer` | liest freigegebene Inhalte; kann einen Beitritt anfragen |

## Eskalation

Bei Bedarf hilft der Plattform-Admin (`peddy@gmx.net`). Für technische
Notfälle siehe [12_Notfallzugang.md](Projekt-Meta-Doku/12_Notfallzugang.md).
