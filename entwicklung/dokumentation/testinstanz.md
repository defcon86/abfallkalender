# Home-Assistant-Testinstanz

Stand: 3. Dezember 2026. Die separate Testinstanz `abfallkalender-ha` wurde mit dem Image `ghcr.io/home-assistant/home-assistant:2026.11.3` und der Zeitzone `Europe/Berlin` betrieben. HTTPS und WebSocket-Verbindung wurden am 1. Dezember geprüft.

Die [Compose-Vorlage](../deploy/compose.yaml) enthält aus Datenschutzgründen **Beispieladressen und Beispielpfade**. Diese sind nicht erreichbar und müssen vor Verwendung ersetzt werden. Die lokale, nicht versionierte Konfiguration liegt in `.local/compose.yaml`; tatsächliche Adressen, Zugangsdaten und Backup-Schlüssel gehören nicht ins Repository.

Die Testinstanz nutzt Docker-Bridge-Netzwerk, keine privilegierten Geräte und keine D-Bus-Freigabe. Automatische Geräteerkennung und Hardware-Integrationen können eingeschränkt sein. Home Assistant Container bietet keinen Supervisor/App-Store.

## Installierte Testkomponenten

Im Konfigurationsverzeichnis liegen die drei experimentellen Custom Components `abfall_upload_probe`, `abfall_storage_probe` und `abfall_series_probe` sowie die frühe Testversion `abfallkalender`. Am 1. Dezember wurden ein Abfallkalender-Eintrag, 14 registrierte Entitäten und die registrierte Dashboard-Ressource festgestellt. Dazu gehören die titelbezogenen Sensoren sowie vier kalenderweite Entitäten: nächste Abholung, Anzeige mit „Heute“/„Morgen“/Datum, Abholung heute und Abholung morgen. Der tatsächliche Zustand der Sensoren ändert sich mit dem Kalender und dem Datum. Die Testversion ist nicht produktiv freigegeben; Details stehen in der [Bedienungsanleitung](../../docs/bedienungsanleitung.md), unter [Entwicklung](entwicklung.md), [Wiederholungen](../../docs/wiederholungen.md) und im [Testprotokoll](upload-spike.md).

## Betrieb

Aus dem Repository-Verzeichnis mit der lokal angepassten Konfiguration:

```sh
docker compose -f .local/compose.yaml ps
docker compose -f .local/compose.yaml logs --tail=100 homeassistant
docker compose -f .local/compose.yaml restart homeassistant
docker compose -f .local/compose.yaml down
docker compose -f .local/compose.yaml up -d
```

`down` entfernt Container und Compose-Netzwerk; die Konfiguration im Bind-Mount bleibt erhalten. Vor einem Update den Konfigurationsordner sichern, die Image-Version bewusst ändern und `docker compose -f .local/compose.yaml up -d` ausführen. Die lokale Compose-Datei ist hostspezifisch; die versionierte Vorlage muss für andere Umgebungen angepasst werden.

Das Originalbackup liegt in `/config/backups` der laufenden Testinstanz. Die isolierte Restore-Umgebung auf Port 8124 wurde nach dem erfolgreichen Test einschließlich Proxy, Netzwerk und wiederhergestellter Kopie entfernt; ihr Aufbau bleibt in `entwicklung/deploy/restore-test.yaml` und `entwicklung/deploy/restore-tcp-proxy.py` dokumentiert. Sie läuft derzeit nicht.

Vor der Umstellung des Datumsformats der Abfallkalender-Markdownkarte wurde der vorherige Dashboard-Stand in einem lokalen Sicherungsverzeichnis auf dem Testhost gesichert. Diese Sicherung enthält Dashboardkonfiguration und wird nicht im Repository gespeichert.
