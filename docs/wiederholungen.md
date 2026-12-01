# Wiederholungen: Bibliotheksprüfung

Stand: 1. Dezember 2026. Der produktive Parserkern lehnt wiederkehrende Termine weiterhin ab. Für eine mögliche Erweiterung wurde die in der Testinstanz bereits vorhandene Bibliothek `ical==14.3.1` separat untersucht. Der lokale Kalender von Home Assistant 2026.11.3 verwendet diese Bibliothek und eine zeitlich sowie zahlenmäßig begrenzte Timeline. `ical` ist eine andere Bibliothek als das bisher im Kern verwendete `icalendar`.

## Ergebnisse

Die ausführbaren synthetischen Versuche liegen in `experiments/recurrence/test_ical_ha.py` und laufen in der Testinstanz:

```sh
docker exec -i abfallkalender-ha python3 - < experiments/recurrence/test_ical_ha.py
```

- Wöchentliche RRULE mit COUNT und EXDATE, ein verschobenes Einzelvorkommen sowie eine abgesagte Serieninstanz lieferten im Beispiel die erwarteten Ergebnisse. STATUS ist dabei ein Enum; zur Filterung ist sein Wert zu verwenden.
- Ein zeitgebundener wöchentlicher Termin blieb im Beispiel beim Wechsel zur Sommerzeit um 11:30 Uhr Ortszeit.
- **Bekannte Abweichung:** Bei einem Ereignis mit DTSTART und RDATE ohne RRULE enthält die Timeline im Versuch die RDATE-Termine, aber nicht den ursprünglichen DTSTART. Der entsprechende Test ist bewusst als erwarteter Fehlschlag markiert. Das muss vor produktiver Nutzung genauer untersucht und korrekt behandelt oder der Fall abgelehnt werden.
- Die zwei bereitgestellten Einzeltermin-Dateien lieferten im Testzeitraum 8 beziehungsweise 94 Instanzen. Keine Dateiinhalte wurden ausgegeben.

Dies ist ein begrenzter Bibliothekstest, kein Beweis vollständiger RFC-Unterstützung. Noch fehlen insbesondere mehrfach veränderte oder abgesagte Serien, RANGE=THISANDFUTURE, RDATE-PERIOD, mehrdeutige Zeitzonen, Duplikat- und Grenzfälle sowie Schutz vor übermäßigem Rechenaufwand. Es ist nicht geklärt, ob und wie die Bibliothek in den bisherigen Kern integriert wird. Ein endlicher Suchhorizont darf nicht als endgültig leerer Kalender ausgegeben werden.

## Nächster Schritt

Weitere gezielte synthetische Tests und Grenzen für Zeitfenster und Anzahl prüfen. Erst danach die Modellierung von Serien-UID und Wiederholungsinstanz sowie die Auflösung und Speicherung festlegen. Bis alle unterstützten Fälle verifiziert sind, muss die bestehende Ablehnung von Wiederholungen erhalten bleiben.

Quellen: [Home Assistant Local Calendar](https://www.home-assistant.io/integrations/local_calendar/), [ical-Entwurf und Timeline](https://github.com/allenporter/ical/blob/main/DESIGN.md), [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545).

## Ergänzende Ergebnisse

Die Quellcodeprüfung von `ical==14.3.1` und zusätzliche Experimente grenzen den RDATE-Fall ein: Bei RDATE ohne RRULE wurde DTSTART in diesem Beispiel nicht als zusätzliches Vorkommen aufgenommen. Eine ausschließlich im Test vorgenommene Ergänzung von DTSTART zum RDATE-Set liefert die erwarteten Termine; EXDATE kann DTSTART dabei weiter ausschließen, und ein bereits vorhandener DTSTART wird nicht doppelt ausgegeben. Diese Korrektur ist nicht im Parser eingebaut und muss für weitere Datentypen und Kombinationen überprüft werden.

Ein weiterer synthetischer Test mit `RECURRENCE-ID;RANGE=THISANDFUTURE` zeigt, dass in dieser Version nur die einzelne Instanz verschoben wurde; spätere Termine blieben auf ihren alten Tagen. Dieser Fall und der unveränderte RDATE-Fall sind ausdrücklich als erwartete Fehlschläge markiert. Nicht unterstützte Serien müssen weiterhin abgelehnt werden, bis sie korrekt behandelt werden können.

Eine minütliche unendliche Serie wurde in einem begrenzten Zeitfenster mit begrenzter Iteratorentnahme geprüft; eine produktive Lösung muss beim Überschreiten ihrer Grenze einen Fehler oder unvollständigen Status melden. Der Versuch belegt keine allgemeine Laufzeitgrenze für komplexe Regeln. Derzeit bestehen zehn Tests, zwei weitere sind erwartete Fehlschläge. Bibliotheksentwurf: [ical DESIGN.md](https://github.com/allenporter/ical/blob/main/DESIGN.md).

## Experimenteller eigenständiger Kern

`waste_collection_core.recurrence.expand_all_day` untersucht eine begrenzte Teilmenge ganztägiger Termine mit RRULE, RDATE und EXDATE unabhängig von der `ical`-Timeline. Sie liefert Termine ausschließlich innerhalb eines expliziten Zeitfensters; ein leeres Ergebnis sagt nichts über Termine außerhalb dieses Fensters aus. Unterstützt werden derzeit nur tägliche, wöchentliche, monatliche und jährliche Regeln mit einer eingeschränkten Auswahl von Regelparametern. RECURRENCE-ID, EXRULE, zeitgebundene Termine, nicht unterstützte Frequenzen und mehrdeutige Regeln werden abgelehnt. Zeitfenster, Serienalter und Anzahl der Ergebnisse sind begrenzt. Diese Funktion ist noch nicht mit `parse_calendar`, dem Dateispeicher oder Home Assistant verbunden; vorhandene Imports lehnen Serien weiterhin ab.

Die synthetischen Kerntests decken RRULE, RDATE, EXDATE, Fenstergrenzen, Ergebnisgrenzen und Fehlerfälle ab. Ein zusätzlicher RRULE-/EXDATE-Smoke-Test wurde in der HA-Testinstanz mit deren vorhandenen Versionen `icalendar==6.3.1` und `python-dateutil==2.9.0.post0` durchgeführt. Die lokale Testumgebung nutzt andere Bibliotheksversionen; ein vollständiger Test auf der HA-Version und die Bewertung von Aufwand und Sicherheit komplexer Regeln stehen noch aus. Verschobene und abgesagte Einzelinstanzen, RANGE=THISANDFUTURE, unbegrenzte Serien im laufenden Betrieb sowie Sensoraktualisierung und Umgang mit erschöpftem Horizont benötigen vor einer Integration ein eigenständiges Konzept.

Ein experimenteller Kalenderfenster-Parser `waste_collection_core.calendar_window.parse_window` verbindet Einzelereignisse und die begrenzte Teilmenge ganztägiger Serien und versieht Serieninstanzen mit ihrer jeweiligen Identität. Er lehnt RECURRENCE-ID und andere nicht unterstützte Formen ab und wird vom Home-Assistant-Prototyp noch nicht verwendet. Beide realen Jahresdateien lieferten im Vergleich mit dem bisherigen Parser dieselben 8 und 94 Termine. Alle 25 aktuellen Kerntests bestanden sowohl mit den lokalen als auch mit den in Home Assistant 2026.11.3 vorhandenen Versionen `icalendar==6.3.1` und `python-dateutil==2.9.0.post0`.

Die experimentelle Fensterabfrage berücksichtigt inzwischen einzelne ganztägige Verschiebungen und Absagen über ihre ursprüngliche RECURRENCE-ID, auch wenn ein Termin in das Abfragefenster hinein oder aus ihm heraus verschoben wurde. Verwaiste, doppelte, zeitgebundene und Bereichsausnahmen (`THISANDFUTURE`) werden abgelehnt. Die Funktion ist weiterhin nicht im aktiven Import. Ein synthetischer Lauf mit 100 Ausnahmen einer 30 Jahre alten täglichen Serie benötigte auf dem Entwicklungshost etwa 1,23 Sekunden; daraus folgt keine garantierte obere Laufzeit für beliebige Eingaben. Die Zahl der Ausnahmen, das Serienalter und die Anzahl ausgegebener Instanzen sind begrenzt; weitere Leistungstests und Integration bleiben offen.

`waste_collection_core.window_store.load_window` erprobt das Zusammenführen mehrerer gespeicherter Dateien für ein vom Aufrufer vorgegebenes Zeitfenster. Serieninstanzen werden anhand UID und ursprünglichem Serienzeitpunkt identifiziert. Unterschiedliche Definitionen derselben UID über Dateien hinweg werden vorsorglich abgelehnt, auch wenn sie sich nur in Metadaten unterscheiden; dies verhindert, dass entfernte oder verschobene Termine aus einem alten Export stillschweigend erhalten bleiben. Das ist eine bewusste Einschränkung bis zu einem geklärten Aktualisierungsmodell. Die Funktion läuft noch nicht im Prototyp und aktualisiert das Fenster nicht selbständig.

Ein zusätzlicher Test deckt den Fall ab, dass eine verschobene Instanz im Serienstamm bereits per EXDATE ausgeschlossen ist: Der Stamm wird für die Prüfung der ursprünglichen Serienzugehörigkeit ohne EXDATE betrachtet, anschließend ersetzt die konkrete Ausnahme diese Instanz. Ausnahmen mit eigenen Wiederholungsregeln werden abgelehnt. Die Funktion bleibt experimentell und ist nicht im laufenden Import eingebunden.

Ein weiterer experimenteller Planungsschnappschuss (`schedule.build_schedule`) wendet ausdrückliche Zuordnungsregeln auf ein begrenztes, rollierendes Fenster an. Konflikte und unzugeordnete Ereignisse werden ausgewiesen; betroffene Müllarten erhalten bei Konflikten keinen möglicherweise falschen nächsten Termin. Ohne Treffer ist nur Aussage nur für das betrachtete Fenster möglich. Die Funktion ist ebenfalls noch nicht mit Home Assistant verbunden.

Ein isolierter Smoke-Test der Planung mit den beiden in der HA-Testinstanz gespeicherten Jahresdateien und exakten Titelregeln ergab für die fünf Müllarten dieselben nächsten Abholtage wie die bestehenden Sensoren; es gab keine Konflikte oder nicht zugeordneten Termine. Der Test verwendete einen gesonderten Kern im temporären Verzeichnis und aktivierte keine Änderungen am laufenden Prototyp.

Vor der experimentellen Mehrdatei-Auswertung werden nun sowohl pro Kalender als auch über alle Dateien hinweg Grenzwerte für Dateien, Serien und Ausnahmen geprüft. Im aktuellen Versuch gelten höchstens 32 Dateien, 128 Serienstämme und 100 Ausnahmen pro Mehrdateiabfrage; Überschreitungen werden gemeldet statt Daten stillschweigend abzuschneiden. Dies sindsetzt keine feste Laufzeitgarantie. Die Grenzwerte sind experimentelle Schutzwerte und noch kein endgültiges Produktverhalten.

## Zeitgebundene Wiederholungen

`waste_collection_core.timed_recurrence.expand_timed` untersucht separat ein begrenztes Fenster zeitgebundener RRULE-/RDATE-/EXDATE-Serien. Die Rückgabe enthält UTC-Zeitpunkte; Fenstergrenzen beziehen sich auf lokale Kalendertage. Zeitzonenlose Termine verwenden die angegebene lokale Zeitzone. Nicht existierende Ortszeiten, unbekannte TZIDs, Ausnahmen über RECURRENCE-ID, hohe Frequenzen und nicht unterstützte Regelparameter werden abgelehnt. Die Funktion ist nicht im laufenden Import oder in Home Assistant aktiviert.

Synthetische Tests prüfen unter anderem den Wechsel zur Sommerzeit, schwebende Zeiten, RDATE/EXDATE und ungültige Zeitzonen. Alle aktuellen Kerntests bestanden mit den lokalen Abhängigkeiten sowie mit den in Home Assistant vorhandenen Versionen; ein zusätzlicher Smoke-Test für die Sommerzeit wurde in der HA-Pythonumgebung ausgeführt. Mehrdeutige Zeiten im Herbst, geänderte Einzelinstanzen, Vollständigkeits- und Normalisierungsgrenzen und die Zusammenführung mit Mehrdateifenstern erfordern weitere Prüfung, bevor eine Integration erfolgen kann.

Die begrenzte Auswertung zeitgebundener Serien ist inzwischen im Serienprototyp aktiv. Die dortige 730-Tage-Fensterabfrage unterstützt zeitgebundene Stammserien ohne Einzeländerungen; RECURRENCE-ID-Ausnahmen für zeitgebundene Termine und THISANDFUTURE bleiben ausgeschlossen. Eine synthetische Serie mit drei Terminen über den Sommerzeitwechsel wurde in einem isolierten HA-Flow und Sensoraufbau getestet; der GUI-Test steht noch aus.
