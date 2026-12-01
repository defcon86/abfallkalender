# Abfallkalender für Home Assistant

Dieses Projekt entwickelt eine lokale Home-Assistant-Custom-Integration für Abholtermine aus iCalendar-Dateien (`.ics`). Geplant sind eine Zuordnung zu Müllarten sowie Sensoren für den nächsten Abholtag und die verbleibenden Tage.

**Status: frühe Entwicklung.** Ein eigenständiger Parser- und Zuordnungskern sowie mehrere experimentelle Home-Assistant-Integrationen sind vorhanden. In der Testinstanz wurden Import, Sensoren und begrenzte Serienfälle erprobt. Eine fertige, produktiv installierbare Integration, eine Mindestversion und ein Veröffentlichungsweg stehen noch aus; insbesondere sind die Regel-GUI und der sichere Austausch einzelner Jahresdateien nicht fertig.

Der Import ist eine lokale Momentaufnahme. Änderungen beim Entsorger erfordern einen erneuten Import; eine automatische Netzwerkaktualisierung gehört nicht zum MVP.

- [Projektplan, Entwicklungsstand und offene Prüfpunkte](docs/projektplan.md)
- [Entwicklung und Tests](docs/entwicklung.md)
- [Testinstanz homeassistant.example.invalid](docs/testinstanz.md)
- [Upload, Speicher und Backup: Testprotokoll](docs/upload-spike.md)
- [Wiederholungen: Prüfungen und Grenzen](docs/wiederholungen.md)
- [GitLab-Issues](https://gitlab.com/dc2c/abfallkalender/-/issues)

Die bereits im Repository liegenden ICS-Dateien unter `ics-files/` enthalten Adressangaben und sind keine anonymisierten Testdaten. Für neue Tests und öffentliche Beispiele synthetische Daten verwenden; Zugangsdaten gehören nicht ins Repository. Eine Projektlizenz ist noch nicht festgelegt.
