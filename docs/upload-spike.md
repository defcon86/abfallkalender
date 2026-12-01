# Datei-Upload: technische Vorprüfung

Stand: 1. Dezember 2026. Untersucht wurde der Quellcode der laufenden Home-Assistant-Container-Version 2026.11.3 (`homeassistant.components.local_calendar.config_flow` und `homeassistant.components.file_upload`). Dies ist eine Quellcodeprüfung; ein eigener Config-/Options-Flow und ein Upload über die Oberfläche wurden damit noch nicht getestet.

## Befunde

- Der integrierte lokale Kalender verwendet `FileSelector` mit `accept=".ics"` im Config Flow und deklariert `file_upload` als Abhängigkeit im Manifest. Der übermittelte Formularwert ist eine Datei-ID, kein dauerhafter Dateipfad.
- `process_uploaded_file(hass, file_id)` liefert innerhalb eines Context Managers einen temporären Pfad und entfernt den Upload beim Verlassen des Contexts, auch bei Fehlern. Der Aufruf und der Zugriff auf die Datei gehören in einen Executor. Die Upload-Daten werden beim regulären Beenden und bei der nächsten Initialisierung nach einem unsauberen Stopp bereinigt; sie sind kein dauerhafter Speicher.
- Der lokale Kalender liest und prüft den Upload im Executor und verschiebt ihn in seinen eigenen Speicher. Für unser Projekt müssen darüber hinaus Dateigröße, Fehlerbehandlung und ein atomarer, erst nach Bestätigung wirksamer Ersatz geprüft werden. Der Upload-Endpunkt selbst hat in dieser Version ein Limit von 100 MiB; unser Kern begrenzt die Datei auf 2 MiB. Das kleinere Limit schützt nicht bereits den Transport zum HA-Upload-Endpunkt.
- Diese Beobachtungen belegen nicht, dass die gleiche Bedienung im Options Flow und mit unserem Vorschau-/Bestätigungsablauf funktioniert. Insbesondere muss eine vorläufige Kopie für die Dauer der Vorschau verwaltet und bei Abbruch, Fehler, Neustart und Entfernen aufgeräumt werden.

## Nächster praktischer Test

Eine isolierte Testintegration für 2026.11.3 mit Datei-Selector und `file_upload`-Abhängigkeit erstellen. Im Config- und Options-Flow einen synthetischen Kalender hochladen, im Executor auf Größe und Struktur prüfen und nur eine datensparsame Vorschau anzeigen. Testen: ungültige und übergroße Datei, fehlende/erneut verwendete Datei-ID, Abbruch, Bestätigung, Neustart und Backup. Zunächst keine bestehende produktive Kalenderdatei überschreiben. Anschließend Ergebnisse und unterstützte Versionen dokumentieren. Für die vollständige GUI-Prüfung wird eine angemeldete Sitzung in der Testinstanz benötigt.
