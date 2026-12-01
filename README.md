# Abfallkalender für Home Assistant

<img src="ak_logo.png" alt="Logo Abfallkalender" width="240">

Eine lokale Home-Assistant-Custom-Integration für Abholtermine aus iCalendar-Dateien (`.ics`). Sie gruppiert erkannte Kalendertitel automatisch und zeigt kommende Abholungen als Sensoren und auf Wunsch in einer eigenen Dashboard-Karte an.

**Status: frühe Testversion.** Die Integration ist auf der Testinstanz mit Home Assistant Container 2026.11.3 eingerichtet. Ein allgemein veröffentlichtes Release, ein bestätigter Installationsweg über den Marketplace und eine unterstützte Mindestversion stehen noch aus. Eine manuelle Testinstallation ist in der [Bedienungsanleitung](docs/bedienungsanleitung.md) beschrieben.

Der aktuelle Funktionsumfang:

- ICS-Dateien lokal per Oberfläche hinzufügen; bestehende Jahresdateien bleiben erhalten. Abgebrochene, ungültige oder widersprüchliche Uploads ersetzen keine vorhandenen Dateien.
- Je erkanntem Titel ein Gerät mit nächstem Abholdatum und Tageszähler; je Kalender eine Gesamtübersicht, Heute-/Morgen-Sensoren und ein Textsensor mit „Heute“, „Morgen“ oder Datum.
- Zehn auswählbare Tonnengrafiken für erkannte Titel sowie eine Dashboard-Karte für die nächste Abholung, auch bei mehreren Tonnen am selben Tag. Datum, Grafik, Name und Titel sind dort einstellbar.
- Bei unklarer Datenlage `unknown`, bei Fehlern oder veralteten Daten `unavailable`, statt eine Abholung zu raten.

Der Import ist eine lokale Momentaufnahme; Änderungen beim Entsorger erfordern einen erneuten Import. Einzelne gespeicherte Dateien können noch nicht per Oberfläche ausgetauscht oder entfernt werden. Die freie Zuordnung mehrerer Kalendertitel zu einer Müllart ist noch nicht implementiert. Die unterstützten Serien und Grenzen sind unter [Wiederholungen](docs/wiederholungen.md) beschrieben.

- [Bedienungsanleitung: Einrichtung, Tonnengrafiken und Dashboard](docs/bedienungsanleitung.md)
- [Projektplan und nächste Schritte](docs/projektplan.md)
- [Veröffentlichungswege und Voraussetzungen](docs/veroeffentlichung.md)
- [Entwicklung und Tests](docs/entwicklung.md)
- [Testinstanz homeassistant.example.invalid](docs/testinstanz.md)
- [Upload, Speicher und Backup: Testprotokoll](docs/upload-spike.md)
- [GitLab-Issues](https://gitlab.com/dc2c/abfallkalender/-/issues)

**Vor einer Veröffentlichung:** Die Dateien unter `ics-files/` enthalten Adressangaben und sind auch in der Git-Historie vorhanden. Ein öffentliches Repository oder ein Mirror muss aus einem überprüften, bereinigten Stand ohne diese Daten und Historie entstehen. Eine Projektlizenz ist noch nicht festgelegt.
