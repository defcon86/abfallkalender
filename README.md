# Abfallkalender für Home Assistant

<img src="entwicklung/ak_logo_2.png" alt="Logo Abfallkalender" width="240">

**Abfallkalender zeigt deine nächsten Müllabholungen in Home Assistant an.** Du importierst eine Kalenderdatei (`.ics`) deines Entsorgers; die Integration erkennt die Abfallarten anhand ihrer Termine und erstellt passende Sensoren. Eine mitgelieferte Dashboard-Karte zeigt Datum, Namen und auf Wunsch Tonnengrafiken – auch wenn mehrere Tonnen am selben Tag abgeholt werden.

Die Integration arbeitet lokal. Ein Import ist eine Momentaufnahme: Wenn der Entsorger Termine ändert, musst du eine aktualisierte Datei selbst importieren. Eine automatische Abfrage beim Entsorger findet nicht statt.

**Entwicklungsstand:** frühe Testversion, erprobt mit Home Assistant Container 2026.11.3. Eine Mindestversion und weitere Installationsarten sind noch nicht bestätigt. Es gibt noch kein veröffentlichtes Release und keinen bestätigten Installationsweg über Marketplace oder HACS. Die Installation erfolgt derzeit manuell; Updates müssen ebenfalls manuell eingespielt werden.

## Was benötigst du?

- Eine laufende Home-Assistant-Installation und Administratorzugriff.
- Zugriff auf deren Konfigurationsverzeichnis, um Dateien zu kopieren.
- Eine `.ics`-Datei mit Abholterminen, zum Beispiel als Download von deinem Entsorger. Eine PDF-Datei oder ein Kalenderlink allein genügt nicht.
- Zugang zu diesem Repository, um die Integrationsdateien herunterzuladen.

## Installation und Einrichtung

1. Lade das [GitHub-Repository](https://github.com/defcon86/abfallkalender) als Archiv herunter und entpacke es auf deinem Computer.
2. Kopiere den vollständigen Ordner `custom_components/abfallkalender` aus dem Archiv in das Home-Assistant-Konfigurationsverzeichnis nach `custom_components/abfallkalender`. In Home Assistant heißt dieses Verzeichnis häufig `/config`; erstelle `custom_components`, falls es fehlt.
3. Starte Home Assistant neu. Öffne anschließend **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach **Abfallkalender**.
4. Wähle die `.ics`-Datei auf deinem Computer aus. Prüfe die Anzahl der erkannten Termine in der Vorschau und bestätige den Import.
5. Optional: Öffne beim Integrationseintrag **Konfigurieren → Tonnengrafik zuordnen**, wähle einen Kalendertitel und anschließend eine Grafik.

Für die mitgelieferte Dashboard-Karte registrierst du einmalig die Ressource `/abfallkalender/abfallkalender-card.js` als **JavaScript-Modul** und fügst danach die Karte im Dashboard-Editor hinzu. Die [Bedienungsanleitung](docs/bedienungsanleitung.md) erklärt Installation, Einrichtung und Karte Schritt für Schritt.

## Was wird angezeigt?

Für jeden erkannten Kalendertitel – etwa „Biotonne“ – erstellt die Integration ein Gerät mit dem nächsten Abholdatum und der Anzahl der Tage bis dahin. Zusätzlich gibt es pro Kalender eine Gesamtübersicht sowie Sensoren für Abholungen heute und morgen. Titel mit unterschiedlicher Schreibweise können als getrennte Abfallarten erscheinen; frei definierbare Zuordnungsregeln gibt es noch nicht.

Die Berechnung nutzt ein rollierendes Zeitfenster von 730 Tagen und die in Home Assistant eingestellte Zeitzone. Sind Daten unklar oder nicht verfügbar, zeigen die Sensoren `unknown` beziehungsweise `unavailable` an. Das bedeutet nicht automatisch, dass keine Abholung stattfindet. Einzelheiten und Hilfe stehen in der [Bedienungsanleitung](docs/bedienungsanleitung.md#verhalten-und-fehlerbehebung).

Weitere Jahresdateien kannst du hinzufügen. Eine aktualisierte Datei lässt sich ersetzen, ohne andere Jahresdateien zu entfernen. Die unterstützten Wiederholungen und ihre Grenzen sind unter [Wiederholungen](entwicklung/dokumentation/wiederholungen.md) beschrieben.

## Dokumentation und Rückmeldung

- [Bedienungsanleitung](docs/bedienungsanleitung.md): Installation, Einrichtung, Dashboard, Dateiverwaltung und Fehlerhilfe
- [Entwicklung und Tests](entwicklung/dokumentation/entwicklung.md)
- [Aufbau der Entwicklungsressourcen](entwicklung/README.md)
- [Projektplan](entwicklung/dokumentation/projektplan.md) und [Veröffentlichungsstand](entwicklung/dokumentation/veroeffentlichung.md)
- [Fehler melden oder Vorschläge einreichen](https://github.com/defcon86/abfallkalender/issues), sofern du Zugriff auf das Projekt hast

Kalenderdateien können Adressen oder andere persönliche Daten enthalten. Bitte entferne solche Angaben, bevor du Dateien, Screenshots oder Protokolle weitergibst. Eine Projektlizenz ist noch nicht festgelegt; Rechte für eine Weiterverbreitung sind daher noch zu klären.
