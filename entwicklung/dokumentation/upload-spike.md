# Upload-, Speicher- und Restore-Tests

Stand: 1. Dezember 2026. Die Prüfungen beziehen sich auf die [Home-Assistant-Testinstanz](testinstanz.md) mit Version 2026.11.3. Es handelt sich um experimentelle Integrationen; die Ergebnisse sind nicht automatisch auf eine spätere produktive Integration oder andere Home-Assistant-Versionen übertragbar.

## Technischer Upload-Ablauf

Home Assistants lokaler Kalender verwendet im Config Flow einen `FileSelector` und die Abhängigkeit `file_upload`. Der Formularwert ist eine temporäre Datei-ID. `process_uploaded_file(hass, file_id)` liefert im Context Manager einen temporären Pfad und entfernt den Upload beim Verlassen; Dateizugriff und Verarbeitung gehören in den Executor. Die Upload-Daten sind kein dauerhafter Speicher. Der HA-Endpunkt begrenzt den Upload in dieser Version auf 100 MiB, der experimentelle Kern verarbeitet höchstens 2 MiB; diese kleinere Grenze greift erst nach dem Transport.

## Geprüfte Prototypen

- **Upload-Test:** Zwei gültige Dateien und eine beschädigte Datei wurden über die GUI geprüft. Vorschauabbruch und erneuter Upload über den Options-Flow funktionierten nach Korrektur seines Einstiegsschritts. Der Prototyp speichert nur die bestätigte Ereignisanzahl; aktuell ist kein zugehöriger Eintrag aktiv.
- **Speicher-Test:** GUI-Einrichtung, Hinzufügen einer zweiten Datei, Sensoraktualisierung und Neustart wurden geprüft. Beim Löschen eines Testeintrags verschwand dessen Verzeichnis; der andere Eintrag und seine Dateien blieben erhalten. Die zwei ursprünglichen Jahresdateien waren bytegleich mit den damals lokal vorliegenden Dateien; alle fünf nächsten Abholtermine und Tagesabstände stimmten am 1. Dezember 2026 überein. Bestätigte parallele Imports desselben Eintrags wurden im isolierten Test serialisiert und ein widersprüchlicher Import abgewiesen. Der Speicherprototyp ist zurzeit installiert, aber ohne aktiven Eintrag.
- **Serien-Test:** Die GUI prüfte Ersteinrichtung, weitere Datei, Abbruch, Konflikt und nicht unterstützte Bereichsänderung. Nach einem Neustart blieben die Sensoren erhalten. Ein weiterer GUI-Upload einer synthetischen zeitgebundenen Serie über den Sommerzeitwechsel war erfolgreich. Beim damaligen Test waren ein Eintrag mit drei synthetischen Dateien und sechs Sensoren aktiv; der Prototyp ist inzwischen nicht mehr als Eintrag eingerichtet. Am 1. Dezember 2026 zeigte Problemstoffe den 21. März 2027 und 110 Tage. Weitere Grenzen und Testanweisungen stehen in [Entwicklung](entwicklung.md) und [Wiederholungen](../../docs/wiederholungen.md).

Isolierte Tests mit synthetischen Daten decken darüber hinaus unter anderem leere, beschädigte und übergroße Dateien, fehlende Upload-IDs, Konflikte, begrenzte Zeithorizonte und simulierte Tageswechsel ab. Sie ersetzen weder einen tatsächlich abgewarteten Tageswechsel noch die Prüfung der späteren vollständigen Integration.

## Backup und Wiederherstellung

Ein vom Nutzer erstelltes natives, verschlüsseltes Home-Assistant-Backup wurde zunächst mit der HA-SecureTar-Bibliothek in ein separates Verzeichnis entpackt und in einer netzwerkisolierten Instanz gestartet. Anschließend wurde derselbe Backup-Typ über den Home-Assistant-Restore-Dialog in einer weiteren separaten Instanz wiederhergestellt. Das Protokoll meldete den Abschluss und Neustart; danach waren ein Speicher-Testeintrag, zwei Dateien, 102 Termine und die neu aufgezeichneten erwarteten Sensorwerte vorhanden. Die temporären Instanzen, der TCP-Proxy und die wiederhergestellten Kopien wurden entfernt; die laufende Testinstanz und ihr Originalbackup blieben erhalten.

Dieser dokumentierte Restore testete den damaligen Speicherprototyp. Backup und Wiederherstellung wurden später laut Nutzerrückmeldung vom 3. Dezember 2026 auch erfolgreich geprüft; nähere Details zu diesem späteren Test liegen nicht vor. Die [Home-Assistant-Dokumentation](https://www.home-assistant.io/common-tasks/general/backups/) beschreibt das native Verfahren. Zugangsdaten, Verschlüsselungsschlüssel und Kalenderinhalte gehören weder ins Repository noch in das Testprotokoll.
