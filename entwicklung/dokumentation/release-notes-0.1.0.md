# Abfallkalender 0.1.0

Erste Testversion der lokalen Home-Assistant-Integration für Abholtermine aus iCalendar-Dateien.

- ICS-Dateien importieren sowie zusätzliche Jahresdateien hinzufügen, ersetzen und entfernen.
- Nächste Abholungen und Tage bis zur Abholung pro Kalendertitel als Sensoren anzeigen.
- Kalenderweite Übersicht mit Sensoren für heute und morgen verwenden.
- Tonnengrafiken zuordnen und die mitgelieferte Dashboard-Karte anzeigen; mehrere Abholungen am selben Tag erscheinen gemeinsam.

## Installation und Grenzen

Die [Bedienungsanleitung](../../docs/bedienungsanleitung.md) beschreibt die manuelle Installation und Einrichtung. Die Testversion wurde mit Home Assistant Container 2026.11.3 erprobt. Eine Mindestversion und weitere Installationsarten sind noch nicht bestätigt. Ein Marketplace- oder HACS-Installationsweg ist noch nicht eingerichtet.

Kalenderdateien werden lokal als Momentaufnahme importiert; Änderungen beim Entsorger erfordern einen erneuten Import. Eine freie Zuordnung mehrerer Kalendertitel zu einer Abfallart ist noch nicht verfügbar. Unterstützte Serien und ihre Grenzen stehen unter [Wiederholungen](wiederholungen.md).

Vor der Installation empfiehlt sich ein Home-Assistant-Backup. Bitte persönliche Angaben aus Kalenderdateien und Protokollen entfernen, bevor sie weitergegeben werden.
