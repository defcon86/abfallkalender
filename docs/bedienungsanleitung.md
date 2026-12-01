# Abfallkalender: Bedienungsanleitung

Diese Anleitung beschreibt die **frühe Testversion** der Home-Assistant-Custom-Integration. Sie wurde mit Home Assistant Container 2026.11.3 erprobt; eine allgemein freigegebene Version, eine festgelegte Mindestversion und ein bestätigter HACS-Installationsweg fehlen noch. Der Funktionsumfang und die Einstellungen können sich ändern.

Die Integration liest lokale iCalendar-Dateien (`.ics`) ein und erstellt Sensoren für kommende Abholtermine. Ein Import ist eine Momentaufnahme: Änderungen beim Entsorger erscheinen nicht automatisch in Home Assistant.

## Voraussetzungen

- Eine laufende Home-Assistant-Installation, auf der die Testintegration installiert ist.
- Mindestens eine `.ics`-Datei mit Abholterminen, beispielsweise vom Entsorgungsunternehmen.
- Zugriff auf ein Home-Assistant-Konto, mit dem Integrationen und Dashboards bearbeitet werden können.

Auf der projektspezifischen Testinstanz ist die Integration bereits installiert; siehe [Testinstanz](testinstanz.md). Für eine andere Testinstallation wird das Verzeichnis `custom_components/abfallkalender` aus diesem Repository nach `/config/custom_components/abfallkalender` kopiert und Home Assistant neu gestartet. Danach kann die Integration hinzugefügt werden. Dieser manuelle Weg ist noch kein offiziell freigegebener Installations- oder Updateprozess.

## Kalender einrichten

1. Öffne **Einstellungen → Geräte & Dienste**.
2. Wähle **Integration hinzufügen** und suche nach **Abfallkalender**.
3. Wähle deine `.ics`-Datei aus. Die Integration liest sie lokal ein und prüft, ob sie unterstützt wird.
4. Die Vorschau zeigt die Anzahl der erkannten Termine im aktuellen **730-Tage-Zeitfenster**. Bestätige, um die Datei zu speichern. Bei Abbruch wird sie nicht übernommen.
5. Home Assistant legt für erkannte Ereignistitel Geräte und Sensoren an. Eine Zuordnung der Geräte zu einem Home-Assistant-Bereich ist optional und beeinflusst die Berechnung nicht.

Die Testversion gruppiert Termine automatisch nach ihrem Titel. Führende und abschließende Leerzeichen sowie Groß- und Kleinschreibung werden beim Vergleich ignoriert. So gehören beispielsweise `Biotonne` und ` biotonne ` zusammen. Eine eigene Zuordnung unterschiedlicher Titel zu einer Müllart oder eine Regelbearbeitung über die GUI ist noch nicht verfügbar. Werden Titel im Kalender geändert, können neue Geräte und Entitäten entstehen; das Umbenennen eines Geräts in Home Assistant ändert den Titel in der ICS-Datei nicht.

## Weitere Datei hinzufügen

1. Gehe zu **Einstellungen → Geräte & Dienste → Abfallkalender**.
2. Wähle beim gewünschten Eintrag **Konfigurieren**.
3. Wähle **ICS-Datei hinzufügen**, dann eine weitere `.ics`-Datei aus und bestätige die Vorschau.

Die neue Datei wird **hinzugefügt**; vorhandene Dateien bleiben erhalten. So können beispielsweise Jahresdateien für 2026 und 2027 nebeneinander liegen. Widersprechen sich Dateien bei derselben Kalender-UID, wird der Import abgelehnt und der bisherige Stand bleibt erhalten. Das Löschen des gesamten Integrationseintrags entfernt dessen gespeicherte Dateien; eine spätere Neueinrichtung kann andere Entitäts-IDs erzeugen.

## Gespeicherte Datei ersetzen oder entfernen

1. Öffne **Einstellungen → Geräte & Dienste → Abfallkalender → Konfigurieren**.
2. Wähle **ICS-Datei ersetzen** oder **ICS-Datei entfernen**. Die Dateiauswahl zeigt eine Kurzkennung sowie den ersten und letzten gefundenen Termin und die Anzahl der Termine im aktuellen 730-Tage-Zeitfenster. Fehlen dort Termine, steht ein entsprechender Hinweis. Die ursprünglichen Dateinamen wurden bisher nicht gespeichert und können deshalb nicht angezeigt werden.
3. Beim Ersetzen: Wähle die bisherige Datei und anschließend die neue `.ics`-Datei. Kontrolliere die Vorschau und bestätige erst dann den Austausch. Ungültige Dateien oder widersprüchliche UID-Definitionen werden abgelehnt; die alte Datei bleibt dabei erhalten.
4. Beim Entfernen: Wähle die Datei und bestätige die angezeigte Auswahl. Bis zur Bestätigung bleibt die Datei erhalten. Die übrigen Dateien und Grafikzuordnungen bleiben bestehen. Die letzte Datei eines Eintrags kann nicht einzeln entfernt werden; sie lässt sich ersetzen oder zusammen mit dem gesamten Integrationseintrag löschen.

Wenn zwischen Auswahl und Bestätigung eine Datei verändert oder bereits gelöscht wurde, wird der Vorgang abgelehnt. Öffne die Dateiauswahl dann erneut. Die Integration berechnet die Übersicht nach erfolgreicher Änderung neu. Entitäten für Titel, die danach nicht mehr vorkommen, können bestehen bleiben und `unknown` anzeigen; Grafikzuordnungen bleiben für denselben normalisierten Titel erhalten.

## Tonnengrafik zuordnen

1. Öffne **Einstellungen → Geräte & Dienste → Abfallkalender** und wähle beim gewünschten Kalender **Konfigurieren**.
2. Wähle **Tonnengrafik zuordnen** und anschließend den erkannten Kalendertitel.
3. Wähle eine der zehn Farbvarianten und bestätige. Mit **Keine Grafik** lässt sich die Zuordnung wieder entfernen. Wiederhole die Schritte für weitere Titel.

Die Zuordnung gilt je Kalender und Kalendertitel; sie ändert weder die ICS-Datei noch die Berechnung. Ändert sich ein Titel im Kalender, kann eine neue Zuordnung erforderlich sein. Es werden nur Titel aus dem aktuellen Zeitfenster angeboten.

Beide Sensoren des zugeordneten Titels stellen die Grafik als Entitätsbild bereit. Um sie in einer Kachelkarte zu sehen, aktiviere dort **Entitätsbild anzeigen**. Manche Kartentypen zeigen stattdessen weiterhin ihr normales Symbol. Die Gesamtübersicht enthält die Grafiken für alle Tonnen am nächsten Abholtag im Attribut `abholungen`.

## Geräte und Entitäten

Für jeden im aktuellen Zeitfenster erkannten Titel gibt es ein Gerät mit:

| Entität | Bedeutung |
| --- | --- |
| **Nächste Abholung** | Datum der nächsten Abholung dieser Abfallart. |
| **Tage bis Abholung** | Ganze Kalendertage bis dahin: heute `0`, morgen `1`. |

Zusätzlich gibt es pro Integrationseintrag ein gemeinsames Kalendergerät mit:

| Entität | Bedeutung |
| --- | --- |
| **Nächste Abholung gesamt** | Nächstes eindeutig bestimmbares Datum über alle Abfallarten. |
| **Nächste Abholung Anzeige** | `Heute`, `Morgen` oder das nächste Datum im Format `TT.MM.JJJJ`. |
| **Abholung heute** | Binärer Sensor: `Ein`, wenn heute eine Abholung bekannt ist. |
| **Abholung morgen** | Binärer Sensor: `Ein`, wenn morgen eine Abholung bekannt ist. |

Die kalenderweiten Entitäten enthalten bei einem bekannten Ergebnis das Attribut `abfallarten` mit den zugehörigen Titeln. Fallen mehrere Abholungen auf denselben Tag, stehen alle erkannten Abfallarten in der Liste. Bei `unknown` kann stattdessen ein Attribut `hinweis` erklären, dass die Kalenderdaten geprüft werden müssen.

Auch der Anzeigesensor enthält die betroffenen `abfallarten` und das ISO-Datum als `abholdatum`. Sein Attribut `hervorheben` ist bei einem Termin heute oder morgen `true`, bei späteren Terminen `false`. Bei unklarer Datenlage bleibt der Zustand `unknown`; bei Fehlern oder veralteten Daten ist der Sensor `unavailable`.

Der Anzeigesensor stellt außerdem ein Kalendersymbol als Entitätsbild bereit: gelb für heute oder morgen, grau für spätere Termine. Um es in einer normalen Home-Assistant-Kachel zu sehen, füge die Entität **Nächste Abholung Anzeige** hinzu und aktiviere im Karteneditor **Entitätsbild anzeigen**. Bei unbekannter Datenlage wird kein gelbes Bild angezeigt.

Alternativ im Code-Editor der Kachel (Entitäts-ID gegebenenfalls ersetzen):

```yaml
type: tile
entity: sensor.abfallkalender_nachste_abholung_anzeige
show_entity_picture: true
```

Ohne `show_entity_picture: true` zeigt die Kachel das normale Home-Assistant-Symbol. Andere Ansichten können das Entitätsbild ebenfalls anders behandeln.

Die **Entitäts-ID** kann von den Beispielen unten abweichen, etwa bei mehreren Kalendern oder wenn eine Entität umbenannt wurde. Du findest sie unter **Einstellungen → Geräte & Dienste → Abfallkalender → Geräte/Entitäten** oder unter **Entwicklerwerkzeuge → Zustände**. Durch Antippen einer Entität lassen sich auch ihre Attribute anzeigen.

## Darstellung im Dashboard

### Abfallkalender-Karte mit grafischem Editor

Die mitgelieferte Karte zeigt automatisch die nächste Abholung und die zugeordneten Tonnengrafiken. Wenn mehrere Tonnen am selben Tag geleert werden, erscheinen sie gemeinsam.

Vor der ersten Verwendung muss ein Administrator die Kartenressource einmalig registrieren:

1. Öffne **Einstellungen → Dashboards → Ressourcen** (gegebenenfalls im Menü oben rechts). Falls der Eintrag fehlt, aktiviere in deinem Benutzerprofil den erweiterten Modus.
2. Wähle **Ressource hinzufügen**, gib als URL `/abfallkalender/abfallkalender-card.js` ein und wähle **JavaScript-Modul**.
3. Lade Home Assistant im Browser neu.

Anschließend lässt sich die Karte ohne YAML hinzufügen: Dashboard bearbeiten, **Karte hinzufügen** wählen und nach **Abfallkalender – nächste Abholung** suchen. Wähle im Karteneditor den Sensor **Nächste Abholung gesamt** des gewünschten Kalenders aus und speichere die Karte. Eine automatische Vorauswahl ist möglich, wenn der Sensor bereits einen bekannten Termin hat. Die Tonnengrafiken werden wie im Abschnitt [Tonnengrafik zuordnen](#tonnengrafik-zuordnen) festgelegt. Eine Tonne ohne Grafik erscheint mit ihrem Namen.

Im Karteneditor kannst du den **Kartentitel** ändern und **Titel anzeigen**, **Datum anzeigen**, **Grafik anzeigen** und **Name anzeigen** unabhängig voneinander ein- oder ausschalten. Standardmäßig sind alle sichtbar und der Titel lautet „Nächste Abholung“. Ein leeres Titelfeld stellt den Standardtitel wieder her; das Ausblenden erfolgt über **Titel anzeigen**. Das Datum erscheint beispielsweise als **Heute, 01.12.2026**, **Morgen, 02.12.2026** oder bei späteren Terminen als **Donnerstag, 03.12.2026**. Maßgeblich ist die in Home Assistant eingestellte Zeitzone. Hinweise zu unbekannten Terminen bleiben auch bei ausgeblendetem Datum sichtbar.

Das Kalendersymbol ist gelb, wenn die nächste Abholung heute oder morgen stattfindet. Bei späteren Terminen ist es neutral; bei unbekanntem oder nicht verfügbarem Termin erscheint stattdessen ein Hinweis. Das Symbol bleibt auch sichtbar, wenn das Datum ausgeblendet ist. Die Farben der Tonnengrafiken ändern sich dadurch nicht.

Bei unklarer oder nicht verfügbarer Kalenderabdeckung zeigt die Karte einen Hinweis. Die Testversion wurde für Home Assistant Container 2026.11.3 entwickelt; die Anzeige im Dashboard-Editor muss noch praktisch geprüft werden. Bei einem YAML-verwalteten Dashboard werden Ressourcen stattdessen in dessen YAML-Konfiguration eingetragen.

### Einfache Karten ohne Vorlage

1. Öffne dein Dashboard und wähle **Bearbeiten → Karte hinzufügen**.
2. Wähle eine **Entitätenkarte** oder für einzelne Werte eine **Kachelkarte**.
3. Füge beispielsweise **Nächste Abholung gesamt**, **Abholung heute**, **Abholung morgen** oder die Sensoren einer einzelnen Müllart hinzu und speichere die Karte.

Binäre Sensoren zeigen dabei zunächst `Ein` oder `Aus`. Beim Antippen der Entität findest du die Liste der Müllarten im Attribut `abfallarten`.

### Müllarten direkt als Text anzeigen

Für eine kompakte Übersicht mit den Namen der Tonnen kannst du eine **Markdown-Karte** verwenden. Wähle im Dashboard **Bearbeiten → Karte hinzufügen → Markdown** und füge im **Code-Editor** die folgende Konfiguration ein. Ersetze die drei Entitäts-IDs, falls sie bei dir anders heißen:

```yaml
type: markdown
title: Abfallkalender
entity_id:
  - sensor.abfallkalender_nachste_abholung_gesamt
  - binary_sensor.abfallkalender_abholung_heute
  - binary_sensor.abfallkalender_abholung_morgen
content: |
  {% set naechste_id = 'sensor.abfallkalender_nachste_abholung_gesamt' %}
  {% set datum = states(naechste_id) %}
  {% set arten = state_attr(naechste_id, 'abfallarten') or [] %}
  {% if datum in ['unknown', 'unavailable'] %}
  **Nächste Abholung:** Keine sichere Aussage möglich.
  {% else %}
  {% set datum_de = strptime(datum, '%Y-%m-%d', none) %}
  **Nächste Abholung:** {{ datum_de.strftime('%d.%m.%Y') if datum_de else datum }}{% if arten %} – {{ arten | join(', ') }}{% endif %}
  {% endif %}

  {% set heute_id = 'binary_sensor.abfallkalender_abholung_heute' %}
  {% set heute = states(heute_id) %}
  {% set heute_arten = state_attr(heute_id, 'abfallarten') or [] %}
  {% if heute == 'on' %}
  **Heute:** {{ heute_arten | join(', ') if heute_arten else 'Abfallart nicht bekannt' }}
  {% elif heute == 'off' %}
  **Heute:** Keine Abholung.
  {% else %}
  **Heute:** Keine sichere Aussage möglich.
  {% endif %}

  {% set morgen_id = 'binary_sensor.abfallkalender_abholung_morgen' %}
  {% set morgen = states(morgen_id) %}
  {% set morgen_arten = state_attr(morgen_id, 'abfallarten') or [] %}
  {% if morgen == 'on' %}
  **Morgen:** {{ morgen_arten | join(', ') if morgen_arten else 'Abfallart nicht bekannt' }}
  {% elif morgen == 'off' %}
  **Morgen:** Keine Abholung.
  {% else %}
  **Morgen:** Keine sichere Aussage möglich.
  {% endif %}
```

Das Datum wird im Beispiel im Format `TT.MM.JJJJ` angezeigt. Ersetze eine Entitäts-ID sowohl in der Liste `entity_id` als auch im jeweiligen `set`-Ausdruck. [Home Assistant dokumentiert die Markdown-Karte und ihre Vorlagen](https://www.home-assistant.io/dashboards/markdown/).

### Nächste Tonnen mit Grafik in einer Markdown-Karte

Diese Karte zeigt automatisch die nächste bekannte Abholung und alle Tonnen, die an diesem Tag geleert werden. Ordne zuerst den Kalendertiteln wie oben beschrieben ihre Tonnengrafiken zu. Wähle **Karte hinzufügen → Markdown → Code-Editor** und füge diese Konfiguration ein:

```yaml
type: markdown
title: Nächste Abholung
entity_id:
  - sensor.abfallkalender_nachste_abholung_gesamt
content: |
  {% set sensor_id = 'sensor.abfallkalender_nachste_abholung_gesamt' %}
  {% set datum = states(sensor_id) %}
  {% if datum in ['unknown', 'unavailable'] %}
  Keine sichere Aussage möglich. Bitte Kalenderdaten prüfen.
  {% else %}
  {% set datum_de = strptime(datum, '%Y-%m-%d', none) %}
  **{{ datum_de.strftime('%d.%m.%Y') if datum_de else datum }}**

  {% for abholung in state_attr(sensor_id, 'abholungen') or [] %}
  {% if abholung.bild %}
  ![Tonne]({{ abholung.bild }})
  {% endif %}
  **{{ abholung.name }}**

  {% endfor %}
  {% endif %}
```

Ersetze `sensor.abfallkalender_nachste_abholung_gesamt` **an beiden Stellen** durch deine tatsächliche Entitäts-ID für **Nächste Abholung gesamt**. Du brauchst keine einzelnen Tonnen-Sensoren in der Karte einzutragen: Datum und Tonnen aktualisieren sich automatisch. Das Datum erscheint als `TT.MM.JJJJ`. Für einen Titel ohne zugeordnete Grafik zeigt die Karte den Namen ohne Bild. Bei unklarer Datenlage erscheint ein Hinweis statt eines geratenen Termins.

## Verhalten und Fehlerbehebung

- **`unknown` statt `Aus`:** Die Testversion trifft keine negative Aussage, wenn der Kalenderzeitraum erschöpft oder eine Zuordnung unklar ist. Für `Aus` muss ein späterer bekannter Termin im selben Kalenderjahr vorliegen. Liegt der früheste zukünftige Termin erst im Folgejahr, bleibt auch die Gesamtübersicht `unknown`. Prüfe, ob die passende Jahresdatei importiert wurde, und sieh in das Attribut `hinweis`.
- **`unavailable`:** Die gespeicherten Daten konnten nicht zuverlässig geladen werden, eine Aktualisierung ist fehlgeschlagen oder der Schnappschuss ist veraltet. Prüfe den Integrationsstatus und die Home-Assistant-Protokolle; teile dabei keine Adressen oder privaten Kalenderinhalte.
- **Ungültige oder nicht unterstützte Datei:** Die Vorschau prüft die ICS-Daten. Die Testversion begrenzt die Dateigröße auf 2 MiB und lehnt unter anderem zeitgebundene Serienausnahmen sowie `RANGE=THISANDFUTURE` ab. Mehr Details und weitere Grenzen stehen unter [Wiederholungen](wiederholungen.md).
- **Konflikt beim Hinzufügen:** Unterschiedliche Definitionen derselben UID in mehreren Dateien werden vorsorglich abgelehnt. Die bestehende Datei bleibt erhalten. Bei einer aktualisierten Jahresdatei verwende **ICS-Datei ersetzen**, statt sie zusätzlich zu importieren.
- **Ein Titel fehlt:** Sensoren entstehen erst für Titel, die im aktuellen 730-Tage-Fenster vorkommen. Kontrolliere die Datei und ihren Zeitraum. Ein nicht erkannter Titel beweist nicht, dass außerhalb des Fensters keine Termine existieren.
- **Anzeige aktualisiert sich nicht:** Die Berechnung wird nach Import und zum lokalen Tageswechsel aktualisiert. Prüfe die Home-Assistant-Zeitzone, den Integrationsstatus und die verwendeten Entitäts-IDs. Ein tatsächlich abgewarteter Tageswechsel ist für diese Testversion noch nicht vollständig geprüft.

Die Kalenderdateien werden lokal im Home-Assistant-Konfigurationsverzeichnis gespeichert und können Adress- oder andere persönliche Daten enthalten. Gib Beispiele nur weiter, wenn sie ausreichend anonymisiert sind.
