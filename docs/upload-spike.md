# Datei-Upload: technische Vorprüfung

Stand: 1. Dezember 2026. Untersucht wurde der Quellcode der laufenden Home-Assistant-Container-Version 2026.11.3 (`homeassistant.components.local_calendar.config_flow` und `homeassistant.components.file_upload`). Dies ist eine Quellcodeprüfung; ein eigener Config-/Options-Flow und ein Upload über die Oberfläche wurden damit noch nicht getestet.

## Befunde

- Der integrierte lokale Kalender verwendet `FileSelector` mit `accept=".ics"` im Config Flow und deklariert `file_upload` als Abhängigkeit im Manifest. Der übermittelte Formularwert ist eine Datei-ID, kein dauerhafter Dateipfad.
- `process_uploaded_file(hass, file_id)` liefert innerhalb eines Context Managers einen temporären Pfad und entfernt den Upload beim Verlassen des Contexts, auch bei Fehlern. Der Aufruf und der Zugriff auf die Datei gehören in einen Executor. Die Upload-Daten werden beim regulären Beenden und bei der nächsten Initialisierung nach einem unsauberen Stopp bereinigt; sie sind kein dauerhafter Speicher.
- Der lokale Kalender liest und prüft den Upload im Executor und verschiebt ihn in seinen eigenen Speicher. Für unser Projekt müssen darüber hinaus Dateigröße, Fehlerbehandlung und ein atomarer, erst nach Bestätigung wirksamer Ersatz geprüft werden. Der Upload-Endpunkt selbst hat in dieser Version ein Limit von 100 MiB; unser Kern begrenzt die Datei auf 2 MiB. Das kleinere Limit schützt nicht bereits den Transport zum HA-Upload-Endpunkt.
- Diese Beobachtungen belegen nicht, dass die gleiche Bedienung im Options Flow und mit unserem Vorschau-/Bestätigungsablauf funktioniert. Insbesondere muss eine vorläufige Kopie für die Dauer der Vorschau verwaltet und bei Abbruch, Fehler, Neustart und Entfernen aufgeräumt werden.

## Nächster praktischer Test

Eine isolierte Testintegration für 2026.11.3 mit Datei-Selector und `file_upload`-Abhängigkeit erstellen. Im Config- und Options-Flow einen synthetischen Kalender hochladen, im Executor auf Größe und Struktur prüfen und nur eine datensparsame Vorschau anzeigen. Testen: ungültige und übergroße Datei, fehlende/erneut verwendete Datei-ID, Abbruch, Bestätigung, Neustart und Backup. Zunächst keine bestehende produktive Kalenderdatei überschreiben. Anschließend Ergebnisse und unterstützte Versionen dokumentieren. Für die vollständige GUI-Prüfung wird eine angemeldete Sitzung in der Testinstanz benötigt.

## Isolierte Testintegration

Unter `experiments/upload_probe/custom_components/abfall_upload_probe/` liegt ein eigenständiger Prototyp für Home Assistant 2026.11.3. Er wurde in der Testinstanz installiert, die Konfiguration geprüft und Home Assistant neu gestartet. Der Config-Flow lässt sich in der HA-Pythonumgebung importieren; die lokale Upload-Prüffunktion wurde mit synthetischen gültigen, leeren, ungültigen und übergroßen Dateien geprüft. Die HTTPS-Oberfläche antwortet nach dem Neustart. Diese Prüfungen ersetzen keinen Upload über die GUI.

In der Testinstanz unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** nach **Abfallkalender Upload-Test** suchen. Eine synthetische `.ics`-Datei auswählen; die Vorschau soll nur die Zahl der VEVENTs zeigen. Nach Bestätigung über **Konfigurieren** denselben Ablauf im Options Flow prüfen. Der Prototyp erzeugt keine Sensoren und speichert nur die bestätigte Anzahl, keine ICS-Datei oder Ereignisinhalte. Bei Abbruch der Vorschau wird kein Eintrag bzw. keine geänderte Option gespeichert. Die eigentliche Upload-Datei wird beim Auslesen durch Home Assistant entfernt. Die Prüfung umfasst noch keine vollständige ICS-Validierung; dies ist keine produktive Integration.

Ausstehend: GUI-Versuch mit gültiger und ungültiger Datei, Abbruch, Neuimport über Optionen sowie Neustart und Bestätigung. Dabei prüfen, ob der Flow auf dieser Version korrekt angezeigt wird und der gespeicherte Zähler erwartungsgemäß erhalten bleibt. Der Prototyp verwendet die in der Testinstanz bereits vorhandene Parser-Version `icalendar==6.3.1`; die endgültige Bibliothekswahl bleibt offen.

## GUI-Rückmeldung

Der Nutzer hat auf der Testinstanz zwei Test-ICS-Dateien erfolgreich über die Oberfläche hochgeladen. Eine beschädigte Testdatei wurde laut seiner Rückmeldung korrekt erkannt und nicht übernommen. Damit sind der praktische Upload und die Fehleranzeige für diese Fälle bestätigt; konkrete Inhalte und einzelne weitere Prüfschritte wurden nicht aufgezeichnet. Ob der Options-Flow, Abbruch, Neustart und der Erhalt der bestätigten Anzahl geprüft wurden, bleibt offen. Die Ergebnisse belegen keine vollständige ICS-Validierung oder produktive Datenhaltung.

Beim GUI-Test bestätigte der Nutzer, dass der Abbruch in der Vorschau funktioniert. Der Options-Flow scheiterte zunächst, weil der erforderliche Einstiegsschritt `init` fehlte. Dieser Schritt wurde ergänzt; der Einstieg wurde in der HA-Pythonumgebung automatisiert geprüft und die aktualisierte Testintegration nach erfolgreicher Konfigurationsprüfung neu gestartet. Ein erneuter vollständiger GUI-Test des Options-Flows steht noch aus.

Nach Korrektur des `init`-Einstiegs hat der Nutzer bestätigt, dass sich ein bestehender Eintrag über **Konfigurieren** mit einer anderen ICS-Datei neu konfigurieren ließ. Zuvor bestätigte er auch den erfolgreichen Abbruch in der Vorschau. Ein Erhalt der gespeicherten Anzahl nach Abbruch oder Neustart sowie Backup/Wiederherstellung wurden nicht bestätigt; eine dauerhafte Dateiablage gehört nicht zu diesem Prototyp.

## Experiment für dauerhaften Speicher

Ein separater Prototyp `Abfallkalender Speicher-Test` liegt unter `experiments/storage_probe` und ist in der Testinstanz installiert. Er nutzt eine eingebettete Momentaufnahme des experimentellen Parser-/Speicherkerns (vor Änderungen mit `waste_collection_core` abgleichen) und die in der Testinstanz verfügbare Version `icalendar==6.3.1`. Die Konfigurationsprüfung und ein synthetischer Schreib-/Lesetest in der HA-Pythonumgebung waren erfolgreich. Der vollständige GUI-Lebenszyklus ist noch nicht geprüft.

Bei der Einrichtung eine ICS-Datei auswählen und die Anzahl bestätigen. Der Inhalt wird erst bei Bestätigung im eintragsspezifischen Verzeichnis unter `/config/.storage/abfall_storage_probe/` gespeichert; ein Abbruch in der Vorschau schreibt nichts. Über **Konfigurieren** kann eine weitere Datei hinzugefügt werden. Das Entfernen des Eintrags soll dessen Verzeichnis löschen. Ein synthetisches Beispiel mit zwei Terminen liegt unter `experiments/storage_probe/fixtures/beispiel.ics`. Der Prototyp ist ausdrücklich nicht produktiv: Er bietet keine Sensoren, keine Auswahl zum Ersetzen einzelner Dateien und keine Bearbeitung von Zuordnungen; Wiederholungen werden abgelehnt. Mehrere gleichzeitig laufende Änderungsflüsse, Absturz zwischen Dateischreiben und Anlage des Config Entry sowie Backup/Wiederherstellung sind noch nicht abgesichert.

Der Nutzer hat den GUI-Test der Einrichtung und des Hinzufügens einer zweiten Datei als erfolgreich bestätigt. Anschließend wurden im eintragsspezifischen Speicherverzeichnis zwei ICS-Dateien festgestellt. Dies bestätigt die Ablage nach dem GUI-Test; ein Test nach Neustart, des Löschens sowie von Backup/Wiederherstellung steht weiterhin aus.

Der Nutzer hat Home Assistant neu gestartet und anschließend erneut eine ICS-Datei hochgeladen; der zuvor angelegte Integrationseintrag war nach seiner Rückmeldung weiterhin sichtbar. Bei der anschließenden Prüfung lagen zwei ICS-Dateien in einem und eine ICS-Datei in einem weiteren eintragsspezifischen Verzeichnis. Damit sind Eintragspersistenz und erneuter Upload nach Neustart beobachtet; ein erneutes fachliches Auslesen aller alten Dateien sowie Backup/Wiederherstellung und Entfernen wurden noch nicht nachgewiesen.

Beim folgenden Test nach Neustart wurden alle gespeicherten Dateien mit dem Kern der Testintegration eingelesen: Der Eintrag mit zwei Jahresdateien enthielt 102 eindeutige Termine, der zweite Eintrag 12. Der Prototyp lädt nun die Dateien bei jedem Einrichtungsstart und stellt pro Eintrag den Diagnosesensor „gespeicherte Termine“ bereit. Nach Neustart wurden beide Sensoren registriert und deren Zustände 102 und 12 im Recorder geprüft. Nach einem bestätigten weiteren Upload löst eine neue Optionsrevision das Neuladen aus; dieser konkrete Ablauf und das Entfernen eines Eintrags müssen noch über die GUI geprüft werden. Der Sensor zählt nur eindeutige unterstützte Termine und bildet noch keine Müllarten ab.

Der Nutzer hat einen weiteren Termin hinzugefügt und bestätigt, dass der Diagnosesensor anschließend auf 13 stieg. Damit ist die Aktualisierung nach bestätigtem weiterem Import für diesen Fall praktisch geprüft. Entfernen eines Eintrags und Backup/Wiederherstellung bleiben offen.

Der Nutzer hat einen Speichertest-Eintrag gelöscht. Anschließend zeigte der Abgleich der HA-Config-Entries mit dem Speicherverzeichnis einen verbleibenden Eintrag mit einem zugehörigen Verzeichnis und zwei ICS-Dateien sowie keine verwaisten Verzeichnisse. Das Entfernen und die Erhaltung des anderen Eintrags sind damit für diesen Fall geprüft. Backup/Wiederherstellung bleibt offen.
