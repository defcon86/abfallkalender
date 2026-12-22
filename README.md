# Abfallkalender für Home Assistant

**Deutsch** · [English](README.en.md)

<img src="entwicklung/ak_logo_2.png" alt="Logo Abfallkalender" width="240">

**Abfallkalender zeigt deine nächsten Müllabholungen in Home Assistant an.** Du importierst eine Kalenderdatei (`.ics`) deines Entsorgers; die Integration erkennt die Abfallarten anhand ihrer Termine und erstellt passende Sensoren. Eine mitgelieferte Dashboard-Karte zeigt Datum, Namen und auf Wunsch Tonnengrafiken – auch wenn mehrere Tonnen am selben Tag abgeholt werden.

![Abfallkalender-Karte mit drei Tonnen am selben Abholtag](entwicklung/graphics/card.png)

*Beispiel der Abfallkalender-Karte in Home Assistant.*

Die Integration arbeitet lokal. Ein Import ist eine Momentaufnahme: Wenn der Entsorger Termine ändert, musst du eine aktualisierte Datei selbst importieren. Eine automatische Abfrage beim Entsorger findet nicht statt.

**Entwicklungsstand:** frühe Testversion, erprobt mit Home Assistant Container 2026.11.3. Der integrierte Marketplace steht ab Home Assistant 2026.11 zur Verfügung.

## Was benötigst du?

- Eine laufende Home-Assistant-Installation und Administratorzugriff.
- Eine `.ics`-Datei mit Abholterminen, zum Beispiel als Download von deinem Entsorger. Eine PDF-Datei oder ein Kalenderlink allein genügt nicht.

## Installation und Einrichtung

<!-- ha-marketplace:exclude-start -->

### Über den Marketplace

[![Abfallkalender im Home-Assistant-Marketplace öffnen](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=defcon86&repository=abfallkalender&category=integration)

Der Button öffnet Abfallkalender im Marketplace deiner Home-Assistant-Instanz. Bestätige bei Bedarf das Hinzufügen des Repositorys und verbinde GitHub, wenn Home Assistant danach fragt. Wähle **Installieren**, starte Home Assistant neu und richte den Kalender unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** ein.

Du kannst das Repository auch unter **Einstellungen → Marketplace → Aus Link hinzufügen** mit der URL `https://github.com/defcon86/abfallkalender` hinzufügen. [Schritt-für-Schritt-Anleitung](docs/bedienungsanleitung.md#über-den-marketplace-installieren)

<!-- ha-marketplace:exclude-end -->

### Integrationsdateien manuell kopieren

1. Lade das [GitHub-Repository](https://github.com/defcon86/abfallkalender) als Archiv herunter und entpacke es auf deinem Computer.
2. Kopiere den vollständigen Ordner `custom_components/abfallkalender` aus dem Archiv in das Home-Assistant-Konfigurationsverzeichnis nach `custom_components/abfallkalender`. In Home Assistant heißt dieses Verzeichnis häufig `/config`; erstelle `custom_components`, falls es fehlt.
3. Starte Home Assistant neu. Öffne anschließend **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach **Abfallkalender**.
4. Wähle die `.ics`-Datei auf deinem Computer aus. Prüfe die Anzahl der erkannten Termine in der Vorschau und bestätige den Import.
5. Optional kannst du unter **Konfigurieren → Tonnengrafiken bearbeiten** die Grafiken aller erkannten Tonnen in einem Formular zuordnen.

Beim Einrichten des Kalenders registriert Abfallkalender die mitgelieferte Karte automatisch als Dashboard-Ressource. Lade danach das Dashboard neu und füge die Karte im Editor hinzu. Für Installationen mit Ressourcenverwaltung per YAML steht der Eintrag in der [Bedienungsanleitung](docs/bedienungsanleitung.md#darstellung-im-dashboard).

## Was wird angezeigt?

Für jeden erkannten Kalendertitel – etwa „Biotonne“ – erstellt die Integration ein Gerät mit dem nächsten Abholdatum und der Anzahl der Tage bis dahin. Zusätzlich gibt es pro Kalender eine Gesamtübersicht sowie Sensoren für Abholungen heute und morgen. Titel mit unterschiedlicher Schreibweise können als getrennte Abfallarten erscheinen; frei definierbare Zuordnungsregeln gibt es noch nicht.

Im Karteneditor kannst du pro Karte den Zeitraum und das Layout wählen. Die Karte zeigt standardmäßig die nächste Abholung. Weitere Optionen sind heute, heute und morgen, heute und der nächste spätere Abholtag sowie die nächsten sieben Tage einschließlich heute. Bei einer leeren Woche kannst du optional den nächsten späteren Termin einblenden. [Einstellungen der Karte](docs/bedienungsanleitung.md#abfallkalender-karte-mit-grafischem-editor)

In der Dashboard-Karte kannst du eine Tonne, die schon an der Straße steht, durch Tippen auf ihre Grafik mit ✅ markieren. Ein zweites Tippen hebt die Markierung auf. Home Assistant speichert sie für den jeweiligen Abholtermin und synchronisiert sie live auf allen geöffneten Karten desselben Kalenders. [Anleitung zur Markierung](docs/bedienungsanleitung.md#tonne-als-bereitgestellt-markieren)

Die Berechnung nutzt ein rollierendes Zeitfenster von 730 Tagen und die in Home Assistant eingestellte Zeitzone. Sind Daten unklar oder nicht verfügbar, zeigen die Sensoren `unknown` beziehungsweise `unavailable` an. Das bedeutet nicht automatisch, dass keine Abholung stattfindet. Einzelheiten und Hilfe stehen in der [Bedienungsanleitung](docs/bedienungsanleitung.md#verhalten-und-fehlerbehebung).

Weitere Jahresdateien kannst du hinzufügen. Eine aktualisierte Datei lässt sich ersetzen, ohne andere Jahresdateien zu entfernen. Die unterstützten Wiederholungen und ihre Grenzen sind unter [Wiederholungen](entwicklung/dokumentation/wiederholungen.md) beschrieben.

## Dokumentation und Rückmeldung

- [Bedienungsanleitung](docs/bedienungsanleitung.md): Installation, Einrichtung, Dashboard, Dateiverwaltung und Fehlerhilfe
- [Fehler melden oder Vorschläge einreichen](https://github.com/defcon86/abfallkalender/issues), sofern du Zugriff auf das Projekt hast


## Lizenz

Der Projektcode steht unter der [GNU General Public License Version 3.0](LICENSE) (GPL-3.0-only). Eingebundene Abhängigkeiten unterliegen ihren jeweiligen Lizenzen.

Die von defcon86 erstellten Tonnengrafiken und Logos stehen unter CC BY 4.0. [Bildlizenz und erfasste Dateien](custom_components/abfallkalender/ASSETS-LICENSE.md)
