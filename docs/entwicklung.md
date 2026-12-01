# Entwicklung und Qualitätssicherung

Der experimentelle Kern verarbeitet einzelne ICS-Ereignisse und Zuordnungsregeln unabhängig von Home Assistant. Eine Integration ist noch nicht implementiert. Der [Projektplan](projektplan.md) definiert Umfang und Abnahmekriterien.

## Erste Arbeitsschritte

1. Upload in Config- und Options-Flow auf einer dokumentierten Home-Assistant-Zielversion praktisch prüfen. Ergebnis, Grenzen und Umgang mit temporären Dateien festhalten.
2. Anonymisierte, selbst erstellte ICS-Fixtures samt erwarteten Ergebnissen und Parservergleich dokumentieren.
3. Mindestversion, Parserbibliothek und unterstützte ICS-Teilmenge festlegen; erst danach Implementierung und reproduzierbare Testumgebung ergänzen.

## Prüfstrategie

Parser und Zuordnung isoliert testen, insbesondere Wiederholungen, Ausnahmen, Zeitzonen, Tageswechsel, Konflikte und beschädigte Eingaben. Integrationstests sollen Config- und Options-Flow, stabile IDs, Fehlerzustände und den Lebenszyklus einschließlich Abbruch, Neustart und Entfernen prüfen. Zusätzlich Upload, Neuimport und Wiederherstellung aus Backup auf unterstützten HA-Installationen manuell prüfen. CI und konkrete Befehle mit dem ersten ausführbaren Code ergänzen.

Testdaten müssen künstlich oder zuverlässig anonymisiert und zur Weitergabe geeignet sein. Keine Zugangs- oder personenbezogenen Daten in Repository, Testausgaben und Issues übernehmen. Probleme sollten eine anonymisierte Reproduktion, die HA-Version und das erwartete sowie beobachtete Verhalten enthalten.

## Vorliegende Jahresdateien

Die Auswertung und die daraus folgenden Aufgaben stehen im [Projektplan](projektplan.md#erkenntnisse-aus-den-bereitgestellten-kalendern-1-dezember-2026). Die echten Dateien unter `ics-files/` enthalten Adressen und sind keine anonymisierten Fixtures. Für automatisierte, weitergebbare Tests zuerst synthetische Beispiele erstellen; Kalenderinhalte nicht in Testlogs ausgeben.

## Kern lokal testen

Python 3.12 oder neuer und eine virtuelle Umgebung mit pip werden benötigt:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
python -m pytest -q
```

Die vorläufig verwendete Parserbibliothek ist `icalendar` 7.3.2; Kompatibilität mit einer konkreten Home-Assistant-Version und endgültige Abhängigkeitswahl sind noch offen. Der Kern unterstützt zurzeit ausschließlich Einzelereignisse. Wiederholungen und Ausnahmen werden ausdrücklich abgelehnt, ebenso fehlende oder doppelte UIDs; es erfolgt keine Zusammenführung von Jahresdateien. Er ist noch keine vollständige ICS-Validierung und nicht für den produktiven Import freigegeben. Upload-Spike und die weiteren Abnahmekriterien stehen aus.

Die Ergebnisse der ersten Quellcodeprüfung des Uploads in Home Assistant 2026.11.3 stehen in der [Upload-Vorprüfung](upload-spike.md). Der praktische Test in einem eigenen Flow steht noch aus.

## Experimenteller Dateispeicher

`waste_collection_core.storage` kann mehrere getrennte Kalenderdateien pro Eintrag verwalten. `preview` validiert die Daten im Speicher; erst `CalendarStore.save` nach ausdrücklicher Bestätigung schreibt sie atomar unter einer generierten ID. Identische UIDs mit gleichem normalisiertem Termin werden zusammengeführt, widersprüchliche UIDs dateiübergreifend abgelehnt. Die Kernlogik läuft synchron und muss in Home Assistant im Executor ausgeführt werden. Im Speicherprototyp werden Schreibzugriffe desselben Eintrags serialisiert. Upload, Neustart, Entfernen und native Backup-Wiederherstellung wurden für den Prototyp praktisch geprüft; die Übertragung auf die endgültige Integration steht aus. Die Daten verbleiben lokal und enthalten gegebenenfalls personenbezogene Kalenderinhalte.

### Sensorprüfung in der Testinstanz

Die experimentellen HA-Sensoren benötigen die Home-Assistant-Pythonumgebung. Nach Installation des aktuellen Speicherprototyps in der Testinstanz lassen sich die synthetischen Tests auf dem Docker-Host ausführen:

```sh
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/config python3 -' < experiments/storage_probe/tests/test_sensor_ha.py
```

Sie prüfen Datumsgrenzen, Sommerzeit als Kalendertagsdifferenz, Titel-Normalisierung und die Registrierung bzw. den Aufruf des Mitternachts-Callbacks. Die Zeit wird dabei simuliert: Ein tatsächlich abgewarteter Tageswechsel und die korrekte Planung durch Home Assistant selbst sind damit noch nicht getestet.

Weitere isolierte Prüfungen des Upload- und Speicherprototyps in der HA-Testumgebung:

```sh
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/config python3 -' < experiments/storage_probe/tests/test_flow_ha.py
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/config python3 -' < experiments/storage_probe/tests/test_lifecycle_ha.py
```

Die Tests verwenden synthetische Dateien und temporäre Verzeichnisse; Upload und Teile des Home-Assistant-Lebenszyklus sind dabei simuliert. Sie prüfen insbesondere Bestätigung, fehlende/fehlerhafte/zu große Dateien, nicht unterstützte Wiederholungen, UID-Konflikte, Options-Flow, Setup und Entfernen. Die vollständige Wiederherstellung des vorhandenen Testbackups wurde ergänzend manuell durchgeführt.

Die Bibliotheksversuche für Serien, einschließlich einer bekannten RDATE-Abweichung, sind unter [Wiederholungen](wiederholungen.md) dokumentiert. Sie ändern die im Kern weiterhin geltende Ablehnung wiederkehrender Termine nicht.

Der isolierte Wiederholungsexperiment-Kern wird mit den regulären `pytest`-Tests geprüft. Er ist nicht an den Import oder an Home Assistant angeschlossen; Details und Einschränkungen stehen in [Wiederholungen](wiederholungen.md).

### Isolierter Coordinator für rollierende Fenster

Ein Coordinator-Prototyp unter `experiments/rolling_probe/` verbindet die experimentelle Fensterabfrage mit Home Assistants `DataUpdateCoordinator`. Er ist nicht in der laufenden Testintegration registriert. Der Test verwendet nur synthetische Dateien, eine temporäre HA-Konfiguration und simulierte Zeit:

```sh
docker exec abfallkalender-ha mkdir -p /tmp/abfall_rolling_probe/rolling_probe
docker cp waste_collection_core abfallkalender-ha:/tmp/abfall_rolling_probe/
docker cp experiments/rolling_probe/coordinator.py abfallkalender-ha:/tmp/abfall_rolling_probe/rolling_probe/coordinator.py
docker cp experiments/rolling_probe/sensors.py abfallkalender-ha:/tmp/abfall_rolling_probe/rolling_probe/sensors.py
docker exec -i abfallkalender-ha sh -c 'PYTHONPATH=/tmp/abfall_rolling_probe python3 -' < experiments/rolling_probe/test_coordinator_ha.py
```

Das Testverzeichnis `/tmp/abfall_rolling_probe` im Container nach dem Test entfernen. Die Tests prüfen die Neuberechnung bei simuliertem Tageswechsel, die Registrierung des täglichen Callbacks und dass ein `CoordinatorEntity` nach fehlgeschlagenem Einlesen `unavailable` meldet. Der Home-Assistant-Coordinator behält intern den letzten Datenschnappschuss bis zur nächsten erfolgreichen Aktualisierung; die Entität darf ihn bei fehlerhafter Aktualisierung nicht als verfügbar anzeigen. Ein echter zeitgesteuerter Tageswechsel und Sensoraktualisierung mit dem Coordinator bleiben offen.

Die zugehörigen experimentellen Sensoren unter `experiments/rolling_probe/sensors.py` wurden isoliert für gültige Daten, Konflikte, ein leeres Fenster und beschädigte Dateien geprüft. Vor der ersten Berechnung, bei einem veralteten Fenster oder nach einem Fehler melden sie sich als nicht verfügbar; ein erfolgreich berechnetes Fenster ohne Treffer ergibt `unknown`. Sie sind noch nicht in Home Assistant installiert.

### Isolierte Home-Assistant-Integration für Serien

Der separate experimentelle Prototyp `Abfallkalender Serien-Test` ist in der Testinstanz installiert. Er nutzt eine eingebettete Momentaufnahme des Fensterkerns; vor Änderungen muss diese mit `waste_collection_core` abgeglichen werden. Über den Config Flow können unterstützte ICS-Dateien nach Bestätigung atomar in einen eigenen Eintrag importiert werden. Weitere Dateien werden vor dem Speichern in einem privaten temporären Verzeichnis zusammen mit dem bisherigen Stand geprüft. Der Prototyp verwendet ein rollierendes Fenster von 730 Kalendertagen, gruppiert dessen Termine automatisch nach normalisiertem Titel und aktualisiert im Test die Datums- und Tagessensoren täglich. Eine Regel-GUI, Austausch einzelner Dateien und echte Geräte fehlen. Zeitgebundene Serien ohne zusätzliche Einzeländerungen sind in begrenztem Umfang unterstützt; zeitgebundene Serienausnahmen und Bereichsausnahmen wie `THISANDFUTURE` werden abgelehnt. Das Experiment ist nicht für produktiven Einsatz freigegeben.

Die Integrationstests verwenden ausschließlich synthetische Dateien, simulierte Flows und eine temporäre HA-Konfiguration. Der Test eines tatsächlichen Tageswechsels und der praktische GUI-Ablauf stehen noch aus. Wenn im gesamten aktuellen Fenster keine Termine vorhanden sind, werden keine Sensoren für darin nicht erkannte Titel angelegt; dies bedeutet nicht, dass außerhalb des Fensters keine Termine existieren. Wird das Fenster oder die Datei ungültig, sind vorhandene Sensoren nicht verfügbar. Ein Absturz nach Dateischreiben und vor Anlegen des Config Entry kann ein verwaistes Verzeichnis hinterlassen.

Für einen wiederholbaren Test in der Testinstanz:

```sh
docker exec abfallkalender-ha mkdir -p /tmp/series_probe_test/custom_components
docker cp experiments/series_probe/custom_components/abfall_series_probe abfallkalender-ha:/tmp/series_probe_test/custom_components/
docker cp experiments/series_probe/fixtures/serie.ics abfallkalender-ha:/tmp/series_probe_test/serie.ics
docker cp experiments/series_probe/fixtures/zeitserie.ics abfallkalender-ha:/tmp/series_probe_test/zeitserie.ics
docker exec -i abfallkalender-ha sh -c 'cd /tmp/series_probe_test && PYTHONPATH=/tmp/series_probe_test python3 -' < experiments/series_probe/tests/test_series_ha.py
```

Das Testverzeichnis `/tmp/series_probe_test` im Container anschließend entfernen. Der Fehler bei der absichtlich beschädigten Datei ist Teil des Tests.


Der Nutzer hat den ersten GUI-Upload der synthetischen Serie bestätigt. Danach waren in der Testinstanz eine Datei und zwei Sensoren registriert; die Biotonne zeigte am 1. Dezember 2026 den 2. Dezember und einen verbleibenden Tag. Ein weiterer isolierter Test erprobte den Options-Flow mit einer zweiten künstlichen Abfallart und die dynamische Erzeugung zweier zusätzlicher Sensoren. Dieser Options-Flow wurde noch nicht über die reale GUI geprüft; dafür liegt `experiments/series_probe/fixtures/serie_papier.ics` bereit.

Der Options-Flow des Serienprototyps wurde anschließend vom Nutzer über die GUI mit der synthetischen Papiertonnen-Datei geprüft. Es waren zwei Dateien und vier Sensoren vorhanden; beide Abfallarten zeigten für den 1. Dezember 2026 den 2. Dezember und einen Tag Abstand. Ein daraufhin durchgeführter Neustart der Testinstanz erhielt beide Dateien und zeichnete alle vier Sensorwerte erneut auf. Ein tatsächlich abgewarteter lokaler Tageswechsel ist weiterhin offen.

Für die noch offene GUI-Prüfung von Fehlern im Serienprototyp stehen zwei synthetische Dateien bereit: `serie_nicht_unterstuetzt.ics` enthält eine Bereichsänderung `THISANDFUTURE` und muss schon beim Upload abgelegelehnt werden; `serie_konflikt.ics` ist für sich genommen auswertbar und zeigt zwei Termine, widerspricht aber einem bereits vorhandenen Testserien-UID. Bei der Bestätigung muss der Konflikt abgewiesen werden, ohne die bereits gespeicherten Dateien zu verändern. Der Konfliktfall wurde mit diesen Fixtures isoliert in der HA-Pythonumgebung erprobt, der vollständige Oberflächendialog steht noch aus.

Der Nutzer hat beide GUI-Fehlertests des Serienprototyps bestätigt: Die nicht unterstützte Bereichsänderung wurde beim Upload zurückgewiesen, und der widersprüchliche Folgeimport wurde bei Bestätigung abgelehnt. Danach lagen weiterhin genau zwei Kalenderdateien ohne temporäre Staging-Verzeichnisse vor; alle vier bisherigen Sensoren zeigten unveränderte Werte.

Im Serienprototyp ist jetzt auch die begrenzte zeitgebundene Serienauswertung eingeschaltet. Eine synthetische wöchentliche Serie über den Sommerzeitwechsel wurde in simuliertem HA-Flow und Sensoraufbau geprüft; sie wird unter `experiments/series_probe/fixtures/zeitserie.ics` bereitgestellt. Ein GUI-Test steht noch aus.
