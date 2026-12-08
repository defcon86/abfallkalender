# Wiederholungen

**Deutsch** · [English](recurring-events.en.md)

Stand: 1. Dezember 2026. Der Serienprototyp ist ein experimenteller Test in Home Assistant 2026.11.3, keine produktiv freigegebene Integration. Sein eingebetteter Kern ist eine Momentaufnahme der Module unter `entwicklung/waste_collection_core/`; nach Änderungen dort muss die Kopie bewusst aktualisiert und getestet werden.

## Aktuell unterstützter Teil

Der getrennte Fensterparser verarbeitet Einzeltermine und die experimentell geprüfte Teilmenge von RRULE, RDATE und EXDATE. Ganztägige Serien können einzelne verschobene oder abgesagte Instanzen über ihre ursprüngliche RECURRENCE-ID enthalten, auch wenn ein Termin in das Abfragefenster hinein oder aus ihm heraus verschoben wurde. Eine solche Instanz kann im Stamm bereits mit EXDATE ausgeschlossen sein. Für zeitgebundene Stammserien werden UTC-Zeitpunkte berechnet, während die Fenstergrenzen lokale Kalendertage verwenden. Zeitzonenlose Uhrzeiten erhalten die konfigurierte lokale Zeitzone.

Der Serienprototyp verwendet ein rollierendes Fenster von 730 Kalendertagen und gruppiert dessen Termine automatisch nach normalisiertem Ereignistitel. Ein Treffer wird nur für dieses Fenster berechnet. Gibt es darin keinen zukünftigen Termin, bedeutet das nicht, dass außerhalb des Fensters keine weiteren Abholungen existieren. Für Titel, die im aktuellen Fenster nicht vorkommen, werden erst Sensoren angelegt, wenn sie bei einer Aktualisierung erkannt werden. Bei einem fehlgeschlagenen Einlesen oder einem Fenster vom Vortag sind vorhandene Sensoren nicht verfügbar; ein erfolgreich berechnetes Fenster ohne Treffer führt bei vorhandenen Sensoren zu `unknown`.

## Grenzen

Nicht unterstützt sind unter anderem zeitgebundene RECURRENCE-ID-Ausnahmen, `RANGE=THISANDFUTURE`, EXRULE, RDATE-PERIOD sowie zu häufige oder sonst nicht unterstützte Regelparameter. Nicht existierende Ortszeiten, unbekannte TZIDs, verwaiste oder doppelte Ausnahmen werden abgelehnt. Unterschiedliche Definitionen derselben UID über Dateien hinweg gelten vorsorglich als Konflikt, selbst wenn sie sich nur in Metadaten unterscheiden. So werden entfernte oder verschobene Termine nicht stillschweigend aus einem alten Export übernommen. Ein benutzbares Austauschmodell für neue Versionen einer Datei fehlt noch.

Für die experimentelle Mehrdateiabfrage gelten höchstens 32 Dateien, 128 Serienstämme und 100 Ausnahmen pro Abfrage. Pro Serie werden höchstens 1.000 Termine in einem maximal fünfjährigen Fenster ausgewertet; ein Serienbeginn darf nicht mehr als 50 Jahre vor dem Fenster liegen. Überschreitungen werden gemeldet statt Daten stillschweigend abzuschneiden. Dies ist keine feste Laufzeitgarantie. Ein synthetischer Test mit 100 Ausnahmen einer 30 Jahre alten täglichen Serie benötigte auf dem Entwicklungshost etwa 1,23 Sekunden.

## Tests und Bibliotheksvergleich

Die synthetischen Kerntests prüfen unter anderem Fenstergrenzen, Wiederholungen und Ausnahmen, Konflikte, zeitgebundene Serien sowie den Sommerzeitwechsel. Ein Beispiel für eine mehrdeutige Herbstzeit verwendet das erste Vorkommen. Der GUI-Test mit drei synthetischen zeitgebundenen Terminen war erfolgreich; ein tatsächlich abgewarteter Tageswechsel und zeitgebundene Einzeländerungen bleiben offen. Die Tests liefen lokal mit `icalendar==7.3.2` und auch mit den HA-Versionen `icalendar==6.3.1` sowie `python-dateutil==2.9.0.post0`. Konkrete Befehle stehen in [Entwicklung](entwicklung.md).

Separat wurde die in der HA-Testinstanz für den lokalen Kalender vorhandene Bibliothek `ical==14.3.1` untersucht. In synthetischen Beispielen funktionierten wöchentliche RRULE/EXDATE, eine verschobene und eine abgesagte Serieninstanz sowie ein Sommerzeitwechsel. Zwei dokumentierte Fälle sind in `entwicklung/experiments/recurrence/test_ical_ha.py` erwartete Fehlschläge: Eine reine RDATE-Serie ließ in der Timeline den ursprünglichen DTSTART weg, und `THISANDFUTURE` verschob nur die einzelne Instanz. Eine testweise Ergänzung des DTSTART löste den RDATE-Beispielfall, ist aber keine vollständige RFC-Validierung. Der Serienprototyp nutzt statt dieser `ical`-Timeline seinen eigenen experimentellen Fensterkern auf Basis von `icalendar` und `python-dateutil`.

Quellen: [Home Assistant Local Calendar](https://www.home-assistant.io/integrations/local_calendar/), [ical-Entwurf und Timeline](https://github.com/allenporter/ical/blob/main/DESIGN.md), [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545).
