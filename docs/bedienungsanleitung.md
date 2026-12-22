# Abfallkalender: Bedienungsanleitung

**Deutsch** · [English](user-guide.en.md)

Diese Anleitung führt von der Installation bis zur Anzeige der Abholtermine im Dashboard. Sie beschreibt eine **frühe Testversion**, die mit Home Assistant Container 2026.11.3 erprobt wurde. Der integrierte Marketplace steht ab Home Assistant 2026.11 zur Verfügung. Der Funktionsumfang und die Einstellungen können sich ändern.

Die Integration liest lokale iCalendar-Dateien (`.ics`) ein und erstellt Sensoren für kommende Abholtermine. Ein Import ist eine Momentaufnahme: Änderungen beim Entsorger erscheinen nicht automatisch in Home Assistant.

Einrichtung, Optionen sowie Dashboard-Karte und Karteneditor folgen der Sprache in deinem Home-Assistant-Profil. Die Namen der Sensoren und die Texte des Anzeigesensors folgen der Systemsprache. Namen aus der ICS-Datei und selbst vergebene Titel werden wie eingegeben angezeigt.

## Voraussetzungen

- Eine laufende Home-Assistant-Installation und Administratorzugriff.
- Mindestens eine `.ics`-Datei mit Abholterminen, beispielsweise vom Entsorgungsunternehmen.
- Für die Marketplace-Installation eine GitHub-Verbindung in Home Assistant. Wenn du die Dateien manuell kopierst, brauchst du Zugriff auf das Home-Assistant-Konfigurationsverzeichnis.

## Integration installieren

### Über den Marketplace installieren

1. Öffne **Einstellungen → Marketplace → Aus Link hinzufügen**.
2. Gib `https://github.com/defcon86/abfallkalender` ein und wähle **Hinzufügen**. Verbinde auf Aufforderung dein GitHub-Konto. Falls Home Assistant nach dem Typ fragt, wähle **Integration**.
3. Öffne den Eintrag **Abfallkalender** und wähle **Installieren**. Verwende die angebotene aktuelle Version. Die ältere Vorabversion `v0.1.0` wurde vor der Marketplace-Unterstützung veröffentlicht.
4. Starte Home Assistant neu und fahre mit [Kalender einrichten](#kalender-einrichten) fort.

Die Dashboard-Karte kommt mit der Integration. Nach der Kalendereinrichtung kannst du sie wie unter [Darstellung im Dashboard](#darstellung-im-dashboard) beschrieben hinzufügen. [Home-Assistant-Dokumentation zu benutzerdefinierten Repositories](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)

Das mitgelieferte Abfallkalender-Symbol steht Home Assistant nach der Installation zur Verfügung. Für die Marketplace-Vorschau vor der Installation bezieht Home Assistant Symbole über seinen zentralen Katalog. [Home-Assistant-Dokumentation zu Symbolen im Marketplace](https://contributors.home-assistant.io/marketplace/guides/integrations/#brand-images)

### Integrationsdateien manuell kopieren

1. Öffne das [GitHub-Repository](https://github.com/defcon86/abfallkalender) und lade den aktuellen Stand über die Download-Funktion als Archiv herunter. Entpacke das Archiv auf deinem Computer.
2. Öffne das Konfigurationsverzeichnis deiner Home-Assistant-Installation. Innerhalb von Home Assistant heißt es häufig `/config`; über eine Dateifreigabe kann es anders heißen. Es enthält typischerweise die Datei `configuration.yaml`.
3. Erstelle darin bei Bedarf den Ordner `custom_components`.
4. Kopiere aus dem entpackten Archiv den **gesamten** Ordner `custom_components/abfallkalender` in diesen Ordner. Danach muss beispielsweise die Datei `/config/custom_components/abfallkalender/manifest.json` vorhanden sein. Achte darauf, dass kein zusätzlicher `abfallkalender`-Ordner dazwischenliegt.
5. Starte Home Assistant über **Einstellungen → System → Neustart** neu. Ein bloßes Neuladen der Browserseite genügt nicht.
6. Fahre mit [Kalender einrichten](#kalender-einrichten) fort.

Die Auswahl der ICS-Datei bei der Einrichtung erfolgt auf dem Gerät, mit dem du die Home-Assistant-Oberfläche geöffnet hast.

## Kalender einrichten

1. Öffne **Einstellungen → Geräte & Dienste**.
2. Wähle **Integration hinzufügen** und suche nach **Abfallkalender**.
3. Wähle deine `.ics`-Datei aus. Die Integration liest sie lokal ein und prüft, ob sie unterstützt wird.
4. Die Vorschau zeigt die Anzahl der erkannten Termine im aktuellen **730-Tage-Zeitfenster**. Bestätige, um die Datei zu speichern. Bei Abbruch wird sie nicht übernommen.
5. Home Assistant legt für erkannte Ereignistitel Geräte und Sensoren an. Eine Zuordnung der Geräte zu einem Home-Assistant-Bereich ist optional und beeinflusst die Berechnung nicht.

Beispiel: Enthält die Datei kommende Termine mit den Titeln `Biotonne` und `Gelbe Tonne`, entstehen dafür getrennte Geräte. Haben beide am selben Tag einen Termin, führt die Gesamtübersicht beide auf. Zum Ausprobieren der mitgelieferten Karte geht es unter [Darstellung im Dashboard](#darstellung-im-dashboard) weiter.

Die Testversion gruppiert Termine automatisch nach ihrem Titel. Führende und abschließende Leerzeichen sowie Groß- und Kleinschreibung werden beim Vergleich ignoriert. So gehören beispielsweise `Biotonne` und ` biotonne ` zusammen. Eine eigene Zuordnung unterschiedlicher Titel zu einer Müllart oder eine Regelbearbeitung über die GUI ist noch nicht verfügbar. Werden Titel im Kalender geändert, können neue Geräte und Entitäten entstehen; das Umbenennen eines Geräts in Home Assistant ändert den Titel in der ICS-Datei nicht.

## Weitere Datei hinzufügen

1. Gehe zu **Einstellungen → Geräte & Dienste → Abfallkalender**.
2. Wähle beim gewünschten Eintrag **Konfigurieren**.
3. Wähle **ICS-Datei hinzufügen**, dann eine weitere `.ics`-Datei aus und bestätige die Vorschau.

Die neue Datei wird **hinzugefügt**; vorhandene Dateien bleiben erhalten. So können beispielsweise Jahresdateien für 2026 und 2027 nebeneinander liegen. Widersprechen sich Dateien bei derselben Kalender-UID, wird der Import abgelehnt und der bisherige Stand bleibt erhalten. Das Löschen des gesamten Integrationseintrags entfernt dessen gespeicherte Dateien; eine spätere Neueinrichtung kann andere Entitäts-IDs erzeugen.

## Gespeicherte Datei ersetzen oder entfernen

1. Öffne **Einstellungen → Geräte & Dienste → Abfallkalender → Konfigurieren**.
2. Wähle **ICS-Datei ersetzen** oder **ICS-Datei entfernen**. Die Dateiauswahl zeigt eine Kurzkennung, den Datumsbereich im Format `JJJJ-MM-TT` und die Anzahl der Termine im aktuellen 730-Tage-Zeitfenster. Eine `0` steht für ein leeres Zeitfenster, ein Strich für eine nicht lesbare Datei. Die Dateien werden über ihre Kurzkennung identifiziert.
3. Beim Ersetzen: Wähle die bisherige Datei und anschließend die neue `.ics`-Datei. Kontrolliere die Vorschau und bestätige erst dann den Austausch. Ungültige Dateien oder widersprüchliche UID-Definitionen werden abgelehnt; die alte Datei bleibt dabei erhalten.
4. Beim Entfernen: Wähle die Datei und bestätige die angezeigte Auswahl. Bis zur Bestätigung bleibt die Datei erhalten. Die übrigen Dateien und Grafikzuordnungen bleiben bestehen. Die letzte Datei eines Eintrags kann nicht einzeln entfernt werden; sie lässt sich ersetzen oder zusammen mit dem gesamten Integrationseintrag löschen.

Wenn zwischen Auswahl und Bestätigung eine Datei verändert oder bereits gelöscht wurde, wird der Vorgang abgelehnt. Öffne die Dateiauswahl dann erneut. Die Integration berechnet die Übersicht nach erfolgreicher Änderung neu. Entitäten für Titel, die danach nicht mehr vorkommen, können bestehen bleiben und `unknown` anzeigen; Grafikzuordnungen bleiben für denselben normalisierten Titel erhalten.

## Tonnengrafik zuordnen

1. Öffne **Einstellungen → Geräte & Dienste → Abfallkalender** und wähle beim gewünschten Kalender **Konfigurieren**.
2. Wähle **Tonnengrafiken bearbeiten**. Das Formular zeigt alle Kalendertitel im aktuellen Zeitfenster mit ihrer derzeitigen Grafik.
3. Wähle für jede gewünschte Tonne eine der zehn Farbvarianten oder **Keine Grafik**. Bestätige einmal, um alle Änderungen gemeinsam zu speichern.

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

Der Sensor **Nächste Abholung gesamt** stellt im Attribut `vorschau` die bekannten Abholtage für heute und die folgenden sechs Tage bereit. Die Liste enthält zusätzlich den ersten bekannten Abholtag nach heute, falls er außerhalb dieser sieben Tage liegt. Jeder Eintrag enthält `datum` im ISO-Format (`JJJJ-MM-TT`) und `abholungen` mit je einem Eintrag pro Tonne. Darin stehen `name`, `bild` und `bereit`. In `vorschau_unbekannt` stehen die ISO-Daten der sieben Tage, für die keine sichere Aussage möglich ist. Der Sensorzustand, `abfallarten` und `abholungen` beziehen sich weiterhin auf den nächsten Abholtag.

Auch der Anzeigesensor enthält die betroffenen `abfallarten` und das ISO-Datum als `abholdatum`. Sein Attribut `hervorheben` ist bei einem Termin heute oder morgen `true`, bei späteren Terminen `false`. Bei unklarer Datenlage bleibt der Zustand `unknown`; bei Fehlern oder veralteten Daten ist der Sensor `unavailable`. In englischer Systemsprache liefert der Anzeigesensor `Today`, `Tomorrow` oder ein Datum im Format `MM/TT/JJJJ`. Für sprachunabhängige Automationen verwende das ISO-Datum `abholdatum` oder die binären Sensoren.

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

Die mitgelieferte Karte zeigt standardmäßig die nächste Abholung und die zugeordneten Tonnengrafiken. Wenn mehrere Tonnen am selben Tag geleert werden, erscheinen sie gemeinsam.

![Beispiel der Abfallkalender-Karte mit drei Tonnen am selben Abholtag](../entwicklung/graphics/card.png)

Nach dem Einrichten des Kalenders registriert die Integration die Karte automatisch unter **Einstellungen → Dashboards → Ressourcen**. Eine vorhandene Registrierung für die Karte wird weiterverwendet. Lade Home Assistant im Browser neu, damit die Karte im Karteneditor erscheint.

Anschließend lässt sich die Karte ohne YAML hinzufügen: Dashboard bearbeiten, **Karte hinzufügen** wählen und nach **Abfallkalender** suchen. Wähle im Karteneditor den Sensor **Nächste Abholung gesamt** des gewünschten Kalenders aus und speichere die Karte. Eine automatische Vorauswahl ist möglich, wenn der Sensor bereits einen bekannten Termin hat. Die Tonnengrafiken werden wie im Abschnitt [Tonnengrafik zuordnen](#tonnengrafik-zuordnen) festgelegt. Eine Tonne ohne Grafik erscheint mit ihrem Namen.

Im Karteneditor kannst du den **Kartentitel** ändern und **Titel anzeigen**, **Datum anzeigen**, **Grafik anzeigen** und **Name anzeigen** unabhängig voneinander ein- oder ausschalten. Standardmäßig sind alle sichtbar und der Titel lautet „Nächste Abholung“. Bei leerem Titelfeld übernimmt die Karte den Namen des gewählten Zeitraums. Das Datum erscheint beispielsweise als **Heute, 01.12.2026**, **Morgen, 02.12.2026** oder bei späteren Terminen als **Donnerstag, 03.12.2026**. Maßgeblich ist die in Home Assistant eingestellte Zeitzone. Hinweise zu unbekannten Terminen bleiben auch bei ausgeblendetem Datum sichtbar.

Das Kalendersymbol ist gelb, wenn die nächste Abholung heute oder morgen stattfindet. Bei späteren Terminen ist es neutral; bei unbekanntem oder nicht verfügbarem Termin erscheint stattdessen ein Hinweis. Das Symbol bleibt auch sichtbar, wenn das Datum ausgeblendet ist. Die Farben der Tonnengrafiken ändern sich dadurch nicht.

Wähle im Karteneditor **Zeitraum** und **Anordnung** für die jeweilige Karte. Im YAML-Code-Editor kannst du den Zeitraum über `period` einstellen.

| Wert | Angezeigte Abholungen |
| --- | --- |
| `next` (Standard) | Nächster Abholtag, gegebenenfalls heute |
| `today` | Heute |
| `today_tomorrow` | Heute und morgen |
| `today_next` | Heute und der erste Abholtag nach heute |
| `week` | Heute und die folgenden sechs Tage |

Bei **Nächste 7 Tage** erscheint die Option **Bei leerer Woche nächste Abholung anzeigen** (`show_next_if_empty: true`). Sie ist standardmäßig aus. Ist der nächste gesicherte Termin beispielsweise erst in zehn Tagen, zeigt die Karte ihn bei aktivierter Option mit einem Hinweis an.

**Automatisch** (`auto`) passt die Anordnung der Abholtage an die Kartenbreite an und ist voreingestellt. **Nebeneinander** (`horizontal`) lässt sich bei Platzmangel seitlich scrollen. **Untereinander** (`vertical`) zeigt jeden Tag in einem eigenen Abschnitt. **Kompakte Liste** (`compact`) verwendet kleine Tonnengrafiken.

Beispiel für die Wochenansicht im YAML-Editor mit der Entitäts-ID deines Gesamtsensors:

```yaml
type: custom:abfallkalender-card
entity: sensor.abfallkalender_nachste_abholung_gesamt
period: week
layout: compact
show_next_if_empty: true
```

Bei unklarer oder nicht verfügbarer Kalenderabdeckung zeigt die Karte einen Hinweis. Eine leere Vorschau allein bestätigt keine abholfreien Tage.

Wenn du Dashboard-Ressourcen ausdrücklich per YAML verwaltest, ergänze unter dem vorhandenen `lovelace:`-Block in der `configuration.yaml` folgenden Eintrag und lade die Dashboard-Ressourcen neu. [Home-Assistant-Dokumentation zu Dashboard-Ressourcen](https://www.home-assistant.io/dashboards/dashboards/)

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /abfallkalender/abfallkalender-card.js
      type: module
```

#### Tonne als bereitgestellt markieren

Wenn eine Tonne an der Straße steht, tippe in der Karte **Abfallkalender** auf ihre Grafik. Hinter dem Namen erscheint ✅. Tippe erneut, um die Markierung zu entfernen. Wenn die Grafik ausgeblendet ist oder fehlt, tippe auf den Namen. Bei ausgeblendetem Namen erscheint ✅ unter der Grafik. Die Grafik bleibt beim Umschalten an derselben Stelle.

Du kannst jede Tonne an jedem angezeigten Abholtag einzeln markieren. Jede Markierung gilt für genau diese Tonne und dieses Datum. Home Assistant speichert sie und aktualisiert alle geöffneten Karten desselben Kalenders sofort, auch auf anderen Geräten. Beim Neuladen der Seite und beim Neustart von Home Assistant bleibt die Markierung erhalten. Nach dem Wechsel zur Live-Synchronisierung kannst du bisherige Browser-Markierungen einmalig neu setzen.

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

## Aktualisieren und entfernen

Bei einer Marketplace-Installation findest du verfügbare Aktualisierungen unter **Einstellungen → Updates**. Für ein per Link hinzugefügtes Repository braucht Home Assistant weiterhin die GitHub-Verbindung. [Home-Assistant-Dokumentation zu Marketplace-Updates](https://www.home-assistant.io/integrations/marketplace/)

Wenn du die Integrationsdateien manuell kopiert hast, sichere vor einer Aktualisierung deine Home-Assistant-Konfiguration. Lade den neueren Stand herunter, ersetze den gesamten Ordner `custom_components/abfallkalender` und starte Home Assistant neu. Prüfe anschließend Sensoren, Grafikzuordnungen und Dashboard-Karte. Gespeicherte Kalender liegen getrennt vom Integrationsordner im Home-Assistant-Konfigurationsverzeichnis.

Zum Entfernen lösche zunächst unter **Einstellungen → Geräte & Dienste → Abfallkalender** den gewünschten Integrationseintrag. Dabei werden dessen gespeicherte Kalenderdateien gelöscht. Beim Entfernen des letzten Integrationseintrags entfernt Abfallkalender auch die automatisch registrierte Ressourcen-URL. Manuell eingetragene Ressourcen und Karten kannst du bei Bedarf im Dashboard entfernen. Wenn kein Abfallkalender-Eintrag mehr benötigt wird, kannst du anschließend den Ordner `custom_components/abfallkalender` löschen und Home Assistant neu starten. Bewahre die ursprünglichen ICS-Dateien bei Bedarf unabhängig von Home Assistant auf.

## Verhalten und Fehlerbehebung

- **Integration wird nicht gefunden:** Prüfe den Pfad `custom_components/abfallkalender/manifest.json` im Home-Assistant-Konfigurationsverzeichnis und starte Home Assistant vollständig neu. Sieh bei anhaltenden Fehlern in die Home-Assistant-Protokolle.
- **Karte wird nicht angeboten oder geladen:** Kontrolliere die registrierte Ressourcen-URL `/abfallkalender/abfallkalender-card.js` und den Typ **JavaScript-Modul**. Lade anschließend den Browser neu. Prüfe bei einer bestehenden Karte auch, ob der Sensor **Nächste Abholung gesamt** des gewünschten Kalenders ausgewählt ist.
- **Das ✅ fehlt nach einem Update.** Lade das Dashboard vollständig neu. Die registrierte Modul-URL lädt dann automatisch die aktuelle Kartenversion. Tippe in `custom:abfallkalender-card` auf die Grafik oder, falls die Grafik fehlt, auf den Namen.
- **`unknown` statt `Aus`:** Die Testversion trifft keine negative Aussage, wenn der Kalenderzeitraum erschöpft oder eine Zuordnung unklar ist. Für `Aus` muss ein späterer bekannter Termin im selben Kalenderjahr vorliegen. Liegt der früheste zukünftige Termin erst im Folgejahr, bleibt auch die Gesamtübersicht `unknown`. Prüfe, ob die passende Jahresdatei importiert wurde, und sieh in das Attribut `hinweis`.
- **`unavailable`:** Die gespeicherten Daten konnten nicht zuverlässig geladen werden, eine Aktualisierung ist fehlgeschlagen oder der Schnappschuss ist veraltet. Prüfe den Integrationsstatus und die Home-Assistant-Protokolle; teile dabei keine Adressen oder privaten Kalenderinhalte.
- **Ungültige oder nicht unterstützte Datei:** Die Vorschau prüft die ICS-Daten. Die Testversion begrenzt die Dateigröße auf 2 MiB und lehnt unter anderem zeitgebundene Serienausnahmen sowie `RANGE=THISANDFUTURE` ab. Mehr Details und weitere Grenzen stehen unter [Wiederholungen](../entwicklung/dokumentation/wiederholungen.md).
- **Konflikt beim Hinzufügen:** Unterschiedliche Definitionen derselben UID in mehreren Dateien werden vorsorglich abgelehnt. Die bestehende Datei bleibt erhalten. Bei einer aktualisierten Jahresdatei verwende **ICS-Datei ersetzen**, statt sie zusätzlich zu importieren.
- **Ein Titel fehlt:** Sensoren entstehen erst für Titel, die im aktuellen 730-Tage-Fenster vorkommen. Kontrolliere die Datei und ihren Zeitraum. Ein nicht erkannter Titel beweist nicht, dass außerhalb des Fensters keine Termine existieren.
- **Anzeige aktualisiert sich nicht:** Die Berechnung wird nach Import und zum lokalen Tageswechsel aktualisiert. Prüfe die Home-Assistant-Zeitzone, den Integrationsstatus und die verwendeten Entitäts-IDs. Änderungen beim Entsorger erscheinen erst nach dem erneuten Import der Datei.

Die Kalenderdateien werden lokal im Home-Assistant-Konfigurationsverzeichnis gespeichert und können Adress- oder andere persönliche Daten enthalten. Gib Beispiele nur weiter, wenn sie ausreichend anonymisiert sind.
