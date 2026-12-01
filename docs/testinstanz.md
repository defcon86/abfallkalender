# Home-Assistant-Testinstanz

Die separate Testinstanz für dieses Projekt läuft auf dem Docker-Host mit der [Compose-Datei](../deploy/compose.yaml). Sie verwendet das festgelegte Image `ghcr.io/home-assistant/home-assistant:2026.11.3`, Zeitzone `Europe/Berlin` und den persistenten Ordner `/opt/containers/homeassistant-example/config`. Zugriff im lokalen Netz: <http://192.0.2.17:8123/>. Das erste Administratorkonto wird beim Onboarding durch den Nutzer angelegt; Zugangsdaten gehören nicht ins Repository.

Die Instanz nutzt ein Docker-Bridge-Netz mit expliziter Portfreigabe statt Host-Netzwerk und hat keine privilegierten Geräte oder D-Bus-Freigabe. Netzwerkbasierte Geräteerkennung und Hardware-Integrationen können dadurch eingeschränkt sein. Home Assistant Container bietet keinen Supervisor/App-Store. Die Abfallkalender-Integration ist noch nicht implementiert oder installiert.

Betrieb aus dem Repository-Verzeichnis:

```sh
docker compose -f deploy/compose.yaml ps
docker compose -f deploy/compose.yaml logs --tail=100 homeassistant
docker compose -f deploy/compose.yaml restart homeassistant
docker compose -f deploy/compose.yaml down
docker compose -f deploy/compose.yaml up -d
```

`down` entfernt den Container und das Compose-Netzwerk; die Konfiguration im Bind-Mount bleibt erhalten. Vor Updates den Config-Ordner sichern. Zum Update Image-Version in der Compose-Datei bewusst ändern und anschließend `docker compose -f deploy/compose.yaml up -d` ausführen. Die Datei enthält eine hostspezifische IP und muss auf anderen Hosts angepasst werden.

Für einen begrenzten GUI-Versuch ist die experimentelle Integration „Abfallkalender Upload-Test“ installiert. Sie speichert keine Kalenderdateien; Ablauf und Grenzen stehen in der [Upload-Vorprüfung](upload-spike.md).

Für den abgeschlossenen nativen Restore-Test wurde zusätzlich `deploy/restore-test.yaml` mit einem isolierten Docker-Netz und eigenem Verzeichnis `/opt/containers/homeassistant-example-restore-gui/config` gestartet. Auf diesem Host wurde der konfigurierte Port im internen Netz nicht direkt veröffentlicht; ein vorübergehender TCP-Weiterleiter auf `192.0.2.17:8124` verbindet zur isolierten Instanz. Sein Quelltext liegt in `deploy/restore-tcp-proxy.py`; die aktuelle Laufzeitkopie liegt unter `/tmp/abfall-restore-proxy.py` und erhält die aktuelle Container-IP über `RESTORE_IP`. Die Prüfinstanz hatte keinen ausgehenden Netzwerkzugriff. Nach erfolgreicher Prüfung wurden beide temporären Container, ihr Netzwerk und die separate Prüfdatenkopie entfernt; Originalbackup und laufende Instanz blieben erhalten. Die Dateien unter `deploy/` dokumentieren den Testaufbau.
