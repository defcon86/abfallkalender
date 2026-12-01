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
