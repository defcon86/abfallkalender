# Home-Assistant-Testinstanz

Stand: 1. Dezember 2026. Die separate Testinstanz `abfallkalender-ha` läuft auf dem Docker-Host mit dem Image `ghcr.io/home-assistant/home-assistant:2026.11.3`. Ihr Konfigurationsverzeichnis ist `/opt/containers/homeassistant-example/config`; die Zeitzone ist `Europe/Berlin`. Die [Compose-Datei](../deploy/compose.yaml) legt das Image fest und bindet `192.0.2.17:8123` an den Container.

Die geprüfte Browser-Adresse lautet **[https://homeassistant.example.invalid](https://homeassistant.example.invalid/)**. Der Reverse Proxy auf `192.0.2.2` leitet an `http://192.0.2.17:8123` weiter und muss WebSocket-Support aktivieren. Home Assistant vertraut dessen Adresse `192.0.2.2/32` und `X-Forwarded-For`; diese Einstellungen werden in dieser Version unter **Einstellungen → System → Netzwerk → HTTP-Server** verwaltet. Der direkte HTTP-Zugriff ist im lokalen Netz unter [http://192.0.2.17:8123/](http://192.0.2.17:8123/) möglich. HTTPS, Zertifikatsprüfung und WebSocket-Handshake wurden am 1. Dezember geprüft. Zugangsdaten und Backup-Schlüssel gehören nicht ins Repository.

Die Testinstanz nutzt Docker-Bridge-Netzwerk, keine privilegierten Geräte und keine D-Bus-Freigabe. Automatische Geräteerkennung und Hardware-Integrationen können eingeschränkt sein. Home Assistant Container bietet keinen Supervisor/App-Store.

## Installierte Testkomponenten

Im Konfigurationsverzeichnis liegen die drei experimentellen Custom Components `abfall_upload_probe`, `abfall_storage_probe` und `abfall_series_probe` sowie die frühe Testversion `abfallkalender`. Am 1. Dezember wurden ein Abfallkalender-Eintrag, 14 registrierte Entitäten und die registrierte Dashboard-Ressource festgestellt. Dazu gehören die titelbezogenen Sensoren sowie vier kalenderweite Entitäten: nächste Abholung, Anzeige mit „Heute“/„Morgen“/Datum, Abholung heute und Abholung morgen. Der tatsächliche Zustand der Sensoren ändert sich mit dem Kalender und dem Datum. Die Testversion ist nicht produktiv freigegeben; Details stehen in der [Bedienungsanleitung](bedienungsanleitung.md), unter [Entwicklung](entwicklung.md), [Wiederholungen](wiederholungen.md) und im [Testprotokoll](upload-spike.md).

## Betrieb

Aus dem Repository-Verzeichnis:

```sh
docker compose -f deploy/compose.yaml ps
docker compose -f deploy/compose.yaml logs --tail=100 homeassistant
docker compose -f deploy/compose.yaml restart homeassistant
docker compose -f deploy/compose.yaml down
docker compose -f deploy/compose.yaml up -d
```

`down` entfernt Container und Compose-Netzwerk; die Konfiguration im Bind-Mount bleibt erhalten. Vor einem Update den Konfigurationsordner sichern, die Image-Version bewusst ändern und `docker compose -f deploy/compose.yaml up -d` ausführen. Die Compose-Datei enthält eine hostspezifische IP und muss auf anderen Hosts angepasst werden.

Das Originalbackup liegt in `/config/backups` der laufenden Testinstanz. Die isolierte Restore-Umgebung auf Port 8124 wurde nach dem erfolgreichen Test einschließlich Proxy, Netzwerk und wiederhergestellter Kopie entfernt; ihr Aufbau bleibt in `deploy/restore-test.yaml` und `deploy/restore-tcp-proxy.py` dokumentiert. Sie läuft derzeit nicht.

Vor der Umstellung des Datumsformats der Abfallkalender-Markdownkarte wurde der vorherige Dashboard-Stand lokal unter `/opt/containers/homeassistant-example/dashboard-sicherungen/` gesichert. Diese Sicherung enthält Dashboardkonfiguration und wird nicht im Repository gespeichert.
