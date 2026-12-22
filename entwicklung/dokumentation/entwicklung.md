# Entwicklung und Qualitätssicherung

Stand: 22. Dezember 2026. Ein eigenständiger experimenteller Parser- und Zuordnungskern und mehrere Home-Assistant-Prototypen sind vorhanden. Eine frühe Testversion unter `custom_components/abfallkalender/` ist in der Testinstanz installiert. Eine fertige Integration mit frei konfigurierbaren Müllarten und Regeln existiert noch nicht. Der [Projektplan](projektplan.md) beschreibt den Entwicklungsstand und die offenen Arbeiten.

## Kern lokal testen

Benötigt werden Python 3.12 oder neuer sowie eine virtuelle Umgebung mit pip:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
```

Lokal ist `icalendar==7.3.2` festgelegt; `python-dateutil` ist eine direkte Abhängigkeit. Die Kerntests liefen auch mit den in Home Assistant 2026.11.3 vorhandenen Versionen `icalendar==6.3.1` und `python-dateutil==2.9.0.post0`. Eine endgültige Mindestversion und Abhängigkeitswahl für das Produkt stehen noch aus.

`parse_calendar` und `CalendarStore` verarbeiten Einzeltermine und lehnen Serien ab. Der separate Fensterparser und `window_store` können eine begrenzte Teilmenge von Serien und Ausnahmen über mehrere Dateien auswerten; `schedule.build_schedule` verwendet explizite Zuordnungsregeln und weist Konflikte aus. Bei einem Konflikt erhalten betroffene Abfallarten keinen möglicherweise falschen nächsten Termin. Das Zeitfenster und die Anzahl möglicher Dateien, Serien, Ausnahmen und Ergebnisse sind begrenzt; ein leerer Ausschnitt bedeutet nicht, dass außerhalb des Fensters keine Abholung existiert. Details und nicht unterstützte Fälle stehen in [Wiederholungen](wiederholungen.md).

Der Serienprototyp enthält eine Momentaufnahme dieses Kerns unter `entwicklung/experiments/series_probe/custom_components/abfall_series_probe/core/`. Änderungen am eigenständigen Kern müssen vor einem Einsatz ausdrücklich abgeglichen und getestet werden; es gibt keine automatische Synchronisierung.

## Prototypen und Tests

Die auf der [Testinstanz](testinstanz.md) installierten Prototypen sind Testwerkzeuge; die frühe Integration `abfallkalender` ist dort eingerichtet, aber noch nicht produktiv freigegeben. Der Serienprototyp nutzt ein Zeitfenster von 730 Kalendertagen, gruppiert automatisch nach Ereignistiteln und stellt pro Titel einen Datums- und Tageszähler bereit. Neue erkannte Titel werden bei Aktualisierung hinzugefügt; es gibt noch keine Regel-GUI oder Auswahl zum Austausch einzelner Dateien. Zeitgebundene Serienausnahmen sowie `THISANDFUTURE` werden abgelehnt. Praktisch geprüft wurden GUI-Upload, zusätzliche Datei, Fehlerfälle und Neustart; ein echter Tageswechsel steht noch aus. Das [Testprotokoll](upload-spike.md) fasst die Ergebnisse zusammen.

Die folgenden Tests verwenden Home Assistants Pythonumgebung, synthetische Dateien und teilweise simulierte Abläufe. Sie dürfen keine echten Kalenderdaten in Ausgaben schreiben:

```sh
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/config python3 -' < entwicklung/experiments/storage_probe/tests/test_sensor_ha.py
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/config python3 -' < entwicklung/experiments/storage_probe/tests/test_flow_ha.py
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/config python3 -' < entwicklung/experiments/storage_probe/tests/test_lifecycle_ha.py
docker exec -i abfallkalender-ha python3 - < entwicklung/experiments/recurrence/test_ical_ha.py
```

Der Bibliotheksvergleich enthält zwei bewusst als erwartete Fehlschläge markierte Fälle für `ical==14.3.1`; die separaten HA-Prototypen verwenden `icalendar` und `python-dateutil` und haben eigene Grenzen. Die folgenden Tests kopieren jeweils eine Momentaufnahme des Kerns nach `/tmp` **in den Container**, verwenden dort temporäre synthetische Dateien und sollen anschließend ihre Kopie wieder entfernen:

```sh
docker exec abfallkalender-ha mkdir -p /tmp/abfall_rolling_probe/rolling_probe
docker cp entwicklung/waste_collection_core abfallkalender-ha:/tmp/abfall_rolling_probe/
docker cp entwicklung/experiments/rolling_probe/coordinator.py abfallkalender-ha:/tmp/abfall_rolling_probe/rolling_probe/coordinator.py
docker cp entwicklung/experiments/rolling_probe/sensors.py abfallkalender-ha:/tmp/abfall_rolling_probe/rolling_probe/sensors.py
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/tmp/abfall_rolling_probe python3 -' < entwicklung/experiments/rolling_probe/test_coordinator_ha.py
```

```sh
docker exec abfallkalender-ha mkdir -p /tmp/series_probe_test/custom_components
docker cp entwicklung/experiments/series_probe/custom_components/abfall_series_probe abfallkalender-ha:/tmp/series_probe_test/custom_components/
docker cp entwicklung/experiments/series_probe/fixtures/serie.ics abfallkalender-ha:/tmp/series_probe_test/serie.ics
docker cp entwicklung/experiments/series_probe/fixtures/zeitserie.ics abfallkalender-ha:/tmp/series_probe_test/zeitserie.ics
docker exec -i abfallkalender-ha sh -c 'cd /tmp/series_probe_test && PYTHONPATH=/tmp/series_probe_test python3 -' < entwicklung/experiments/series_probe/tests/test_series_ha.py
```

Bei einem absichtlich beschädigten Kalender geben Tests des Coordinators eine erwartete Fehlermeldung aus. Ein erfolgreich berechnetes Fenster ohne Treffer ergibt `unknown`; bei Fehlern oder veraltetem Fenster sind die betreffenden experimentellen Sensoren nicht verfügbar. Die simulierten Tests ersetzen keine praktische Wiederherstellung; diese wurde laut Nutzer später erfolgreich geprüft (Rückmeldung vom 3. Dezember 2026).

Echte Kalenderdateien können Adressangaben enthalten und sind keine anonymisierten Fixtures. Für Tests und öffentliche Beispiele synthetische Daten verwenden; keine Kalenderinhalte oder Zugangsdaten in Logs, Diagnoseexporte, Issues oder Commits übernehmen.

## Erste Testversion „Abfallkalender“

Der Quellcode unter `custom_components/abfallkalender/` basiert auf dem Serienprototyp und ist auf der Testinstanz installiert und eingerichtet. Ein isolierter Test prüfte Upload, Serien, Konflikte, dynamische Sensoren und die Gerätezuordnung mit synthetischen Dateien; die Einrichtung und das Hinzufügen einer zweiten Originaldatei über die GUI waren erfolgreich. Die Testversion gruppiert Termine innerhalb eines rollierenden 730-Tage-Fensters automatisch nach normalisiertem Titel und erstellt pro erkanntem Titel ein Gerät mit Datums- und Tageszähler. Weitere ICS-Dateien werden über den Options-Flow hinzugefügt. Einzelne Dateien können ersetzt oder entfernt werden; frei bearbeitbare Regeln sind noch nicht möglich. Zeitgebundene Serienausnahmen sowie `THISANDFUTURE` werden abgelehnt. Backup und Wiederherstellung wurden laut Nutzer erfolgreich geprüft; nähere Testdetails liegen nicht vor.

Der folgende Test verwendet temporäre Kopien und synthetische Dateien in der Pythonumgebung der Testinstanz; die echten Konfigurationsdateien bleiben unberührt:

```sh
docker exec abfallkalender-ha mkdir -p /tmp/abfall_integration_test/custom_components
docker cp custom_components/abfallkalender abfallkalender-ha:/tmp/abfall_integration_test/custom_components/
docker cp entwicklung/experiments/series_probe/fixtures/serie.ics abfallkalender-ha:/tmp/abfall_integration_test/serie.ics
docker cp entwicklung/experiments/series_probe/fixtures/zeitserie.ics abfallkalender-ha:/tmp/abfall_integration_test/zeitserie.ics
docker exec -i abfallkalender-ha sh -c 'cd /tmp/abfall_integration_test && PYTHONPATH=/tmp/abfall_integration_test python3 -' < entwicklung/experiments/integration_test/test_ha_integration.py
docker exec -i abfallkalender-ha sh -c 'cd /tmp/abfall_integration_test && PYTHONPATH=/tmp/abfall_integration_test python3 -' < entwicklung/experiments/integration_test/test_overview_ha.py
docker exec -i abfallkalender-ha sh -c 'cd /tmp/abfall_integration_test && PYTHONPATH=/tmp/abfall_integration_test python3 -' < entwicklung/experiments/integration_test/test_file_management_ha.py
```

Die neun Dateiverwaltungstests prüfen mit synthetischen Dateien insbesondere atomaren Austausch, Konflikte, Abbruch vor Bestätigung, parallele Änderungen, Entfernen, Schutz der letzten Datei und die Neuberechnung. Die Kopie unter `/tmp/abfall_integration_test` anschließend entfernen. Eine Fehlermeldung zu absichtlich beschädigten Kalenderdaten ist Teil des Tests.

Für die GUI-Prüfung liegen zwei synthetische Dateien unter `entwicklung/experiments/integration_test/fixtures/`: `dateiverwaltung-alt.ics` enthält einen Termin am 08.09.2027, `dateiverwaltung-neu.ics` denselben Termin am 15.09.2027. Der Nutzer meldete den manuellen Ablauf auf der Testinstanz als erfolgreich: Testdatei hinzufügen, auswählen und ersetzen sowie die ersetzte Testdatei entfernen. Die Tests verwenden keine produktiven Jahresdateien.

## Kalenderweite Übersicht

Die frühe Testversion erstellt pro Kalender zusätzlich einen Datumssensor „Nächste Abholung gesamt“, den Textsensor „Nächste Abholung Anzeige“ und die binären Sensoren „Abholung heute“ und „Abholung morgen“. Sie gehören zu einem gemeinsamen Kalendergerät; eine Zuordnung zu einem Home-Assistant-Bereich ist optional. Bei einem bekannten Abholtag enthält das Attribut `abfallarten` alle an diesem Tag betroffenen Titel. Der Gesamtsensor stellt außerdem `abholungen` mit zugeordneten Grafikpfaden für die Dashboard-Karte bereit. Der Textsensor zeigt „Heute“, „Morgen“ oder das deutsche Datum und stellt ein zustandsabhängiges Entitätsbild bereit.

Die eingebundene Dashboard-Karte liegt in `custom_components/abfallkalender/abfallkalender-card.js`, die Tonnengrafiken liegen im selben Integrationsverzeichnis. Beim Laden eines Kalender-Eintrags registriert die Integration das Kartenmodul in der Lovelace-Ressourcenverwaltung im Speichermodus. Sie verwendet vorhandene Modul-Einträge weiter und entfernt beim Löschen des letzten Kalender-Eintrags ihre eigene, über `?managed_by=abfallkalender` erkennbare Ressource.

Die Karte setzt und entfernt Markierungen über den WebSocket-Befehl `abfallkalender/set_bin_ready`. Die Integration prüft die Steuerungsberechtigung für den Gesamtsensor und die Kombination aus Datum und Tonne in der aktuellen Vorschau. Sie speichert Markierungen pro Kalender, Termin und Tonne in Home Assistant. Der Gesamtsensor veröffentlicht sie als `bereit` in den Einträgen von `abholungen`. Lovelace verteilt die Sensoraktualisierung an alle geöffneten Karten. Der Kartenendpunkt liefert bei geändertem JavaScript automatisch eine neue URL mit Inhalts-Hash aus.

### Terminvorschau ab 0.4.0

`core.summary.pickup_preview` wertet die sieben lokalen Kalendertage ab dem Start des aktuellen Zeitfensters aus. Liegt der erste verlässliche Abholtag nach heute später, kommt er zusätzlich in die Vorschau. Eine frühere ungeklärte Zuordnung darf bei dieser Suche nicht übersprungen werden. Bekannte Einzeltermine innerhalb der Woche bleiben auch dann verfügbar, wenn der Gesamtsensor den nächsten Abholtag nicht sicher bestimmen kann.

Der Gesamtsensor veröffentlicht die Gruppen in `vorschau` und die unklaren Tage in `vorschau_unbekannt`. Zustand, `abfallarten` und `abholungen` beziehen sich weiter auf den ersten verlässlichen Termin. Dieselbe Vorschaufunktion begrenzt die zulässigen Markierungen im Coordinator. Die Karte filtert die Vorschau pro Instanz und verwendet für die optionale Folgeabholung den gültigen Sensorzustand nach einer nachweislich leeren Woche. Die [Bedienungsanleitung](../../docs/bedienungsanleitung.md#abfallkalender-karte-mit-grafischem-editor) enthält die Konfigurationswerte und ein YAML-Beispiel.

### Prüfungen der Dashboard-Karte

Karteneditor, Anzeigeoptionen, Datumsformatierung und das Umschalten der Tonnenmarkierung prüfen simulierte Frontendtests mit `node --test entwicklung/tests/frontend/card.test.cjs`. Die Tests prüfen auch, dass die Markierung beim erneuten Laden für denselben Termin erhalten bleibt.

Die registrierte Modul-URL leitet beim Laden des Dashboards auf eine URL mit einem SHA-256-Hash des ausgelieferten JavaScripts weiter. Der Browser speichert nur die Datei unter dieser versionsgebundenen URL. Jede Änderung an der Kartendatei ergibt automatisch eine neue Version. Wenn später weitere JavaScript-Dateien hinzukommen, müssen sich auch deren Lade-URLs bei Inhaltsänderungen ändern. Der Home-Assistant-Integrationstest prüft die Weiterleitung nach einem Dateiaustausch einschließlich bereits registrierter URLs mit manuellem `?v=`-Parameter.

Die Auswertung beruht ausschließlich auf dem importierten, begrenzten Zeitfenster. Eine unklare Zuordnung oder ein erschöpftes Fenster ergibt `unknown`; ein Fehler oder ein veralteter Schnappschuss ergibt `unavailable`. Für eine negative Aussage zu einem Tag wird mindestens ein späterer bekannter Termin im selben Kalenderjahr verlangt. Liegt der früheste zukünftige Termin erst in einem späteren Kalenderjahr, bleibt auch die Gesamtübersicht vorsichtig `unknown`. Dies ist eine konservative Schutzregel, kein Beweis vollständiger Jahresdaten. Bei `unknown` geben die Entitäten einen Hinweis als Attribut aus.

Die vorhandenen 2026- und 2027-Beispielkalender ergaben im isolierten Vergleich für den 1. Dezember 2026 „heute aus“, „morgen an“ und die Biotonne am 2. Dezember als nächste Abholung. Kern- und HA-Tests prüfen außerdem mehrere Abfallarten am selben Tag, nicht zugeordnete oder widersprüchliche Termine sowie Fehler und erschöpfte Kalender.

## Prüfstand 0.4.0 am 22. Dezember 2026

- 66 Python-Kerntests, 22 Node-Kartentests und 22 Integrationstests in Home Assistant 2026.11.3 bestanden. Die Kartentests prüfen alle 20 Kombinationen aus Zeitraum und Layout. Tages- und Jahreswechsel wurden simuliert.
- Eine isolierte Instanz mit frischer Konfiguration und zwei synthetischen ICS-Dateien prüfte Upload, Einrichtung, Sensorattribute und die Wochenansicht. Die optionale Folgeabholung zeigte nach einer leeren Woche den Termin am achten Tag nach heute.
- Zwei WebSocket-Verbindungen empfingen die Markierung eines späteren Termins. Nach einem Neustart blieb sie gesetzt und die gleichnamige Tonne am heutigen Tag blieb unmarkiert.
- Chromium prüfte alle vier Layouts mit breiten und schmalen Karten. Im laufenden HA-Frontend wurden zwei Karten und der Editor für den Test direkt eingebunden. Geprüft wurden Änderungen der Karteneinstellungen, das Einblenden der Folgeabholung und das gemeinsame Aktualisieren der Markierungen.
