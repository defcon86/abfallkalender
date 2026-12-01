# Abfallkalender für Home Assistant

<img src="ak_logo.png" alt="Logo Abfallkalender" width="240">

Dieses Projekt entwickelt eine lokale Home-Assistant-Custom-Integration für Abholtermine aus iCalendar-Dateien (`.ics`). Geplant sind eine Zuordnung zu Müllarten sowie Sensoren für den nächsten Abholtag und die verbleibenden Tage.

**Status: frühe Entwicklung.** Ein eigenständiger Parser- und Zuordnungskern sowie mehrere experimentelle Home-Assistant-Integrationen sind vorhanden. Eine frühe Testversion „Abfallkalender“ unter `custom_components/abfallkalender/` ist in der Testinstanz installiert und über die GUI eingerichtet. Import und Sensoren wurden auch in der Testversion über die Oberfläche erprobt; begrenzte Serienfälle zusätzlich mit separaten Prototypen. Eine fertige, produktiv installierbare Integration, eine Mindestversion und ein Veröffentlichungsweg stehen noch aus; insbesondere sind die Regel-GUI und der sichere Austausch einzelner Jahresdateien nicht fertig.

Die Testversion bietet pro erkanntem Titel ein Gerät mit Abholdatum und Tageszähler. Zusätzlich gibt es pro Kalender eine Gesamtübersicht: nächste Abholung sowie binäre Sensoren für heute und morgen. Ihre Attribute enthalten die betroffenen Müllarten. Bei unklarer oder fehlender Kalenderabdeckung zeigen sie `unknown` oder `unavailable`.

Für erkannte Kalendertitel können Tonnengrafiken in den Integrationsoptionen zugeordnet und auf geeigneten Dashboard-Karten als Entitätsbild angezeigt werden.

Der Import ist eine lokale Momentaufnahme. Änderungen beim Entsorger erfordern einen erneuten Import; eine automatische Netzwerkaktualisierung gehört nicht zum MVP.

- [Bedienungsanleitung: Einrichtung und Dashboard](docs/bedienungsanleitung.md)
- [Projektplan, Entwicklungsstand und offene Prüfpunkte](docs/projektplan.md)
- [Entwicklung und Tests](docs/entwicklung.md)
- [Testinstanz homeassistant.example.invalid](docs/testinstanz.md)
- [Upload, Speicher und Backup: Testprotokoll](docs/upload-spike.md)
- [Wiederholungen: Prüfungen und Grenzen](docs/wiederholungen.md)
- [GitLab-Issues](https://gitlab.com/dc2c/abfallkalender/-/issues)

Die bereits im Repository liegenden ICS-Dateien unter `ics-files/` enthalten Adressangaben und sind keine anonymisierten Testdaten. Für neue Tests und öffentliche Beispiele synthetische Daten verwenden; Zugangsdaten gehören nicht ins Repository. Eine Projektlizenz ist noch nicht festgelegt.
