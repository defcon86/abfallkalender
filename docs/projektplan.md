# Projektplan: Abfallkalender für Home Assistant

Stand: 1. Dezember 2026 · Status: frühe Entwicklung

## Bewertung und Ziel

Der ursprüngliche Entwurf beschreibt den Nutzen, die GUI und die wesentlichen ICS-Risiken gut. Vor der Implementierung fehlten insbesondere überprüfbare Festlegungen für Tagesgrenzen, Konflikte, begrenzte Wiederholungen, den Lebenszyklus eines Imports und den Umgang mit Fehlern. Diese sind unten ergänzt. Die Upload-Schnittstelle, die Parserwahl, die unterstützte Home-Assistant-Version und die Verteilung sind vor einer verbindlichen Zusage praktisch zu prüfen.

Geplant ist eine lokale Custom Integration, die eine vom Nutzer ausgewählte iCalendar-Datei einliest, Termine Abfallarten zuordnet und deren nächste Abholtage als Sensoren bereitstellt. Ein Import ist eine Momentaufnahme: Änderungen beim Entsorger erscheinen erst nach einem erneuten Import. Eine eigene Dashboard-Karte und mehrere kalenderweite Sensoren sind inzwischen Teil der Testversion. Netzabfrage, eigene Benachrichtigung und Kalenderentität sind weiterhin nicht umgesetzt; Automationen bleiben Sache von Home Assistant.

## Angestrebter Nutzerablauf und Umfang

Die folgenden Punkte beschreiben das Ziel; die Testversion gruppiert derzeit automatisch nach Titel und bietet noch keine Regelbearbeitung oder Konfliktvorschau.

1. Integration in Home Assistant hinzufügen und eine `.ics`-Datei hochladen.
2. Erkannte Titel und einige kommende Termine anzeigen; Datei- und Parsingfehler verständlich melden.
3. Mindestens eine Abfallart mit Namen und einer oder mehreren Titelregeln anlegen. Konflikte und nicht zugeordnete Titel anzeigen, Konflikte vor Abschluss auflösen.
4. Vorschau bestätigen. Pro Abfallart ein Gerät und Sensoren anlegen.
5. Über die Integrationseinstellungen Regeln bearbeiten oder eine neue Datei importieren. Ein fehlgeschlagener oder abgebrochener Import darf den bisherigen gültigen Stand nicht ersetzen.

Mehrere Kalendereinträge bzw. Haushalte sollen unabhängig nebeneinander funktionieren. Abfallarten benötigen intern erzeugte, dauerhafte IDs, die bei Umbenennung und Neuimport erhalten bleiben. Beim Löschen einer Abfallart werden ihre Entitäten ordnungsgemäß entfernt; beim Entfernen eines Eintrags werden nur dessen eigene gespeicherte Dateien gelöscht. Verhalten bei Backup/Wiederherstellung und Abbruch in jedem Schritt testen.

## Fachliche Regeln

- Titel für den Vergleich trimmen und Unicode-normalisieren; Vergleich ohne Groß-/Kleinschreibung. Exakte Regeln haben Vorrang vor Enthält-Regeln. Treffen mehrere Regeln gleicher Priorität auf verschiedene Abfallarten zu, ist der Termin ein Konflikt und wird nicht stillschweigend zugeordnet. Mehrfachzuordnung ist nicht Teil des MVP.
- Für die Abholung zählt der **lokale Kalendertag in der Home-Assistant-Zeitzone**. Ganztägige DTSTART-Werte bleiben unveränderte Kalenderdaten; zeitbehaftete Werte werden in die HA-Zeitzone umgerechnet. Zeitwerte ohne Zeitzone werden als lokale HA-Zeit interpretiert. Ein Termin bleibt bis zum Ende seines Abholtages relevant, auch wenn seine Uhrzeit bereits vergangen ist. Mehrtägige Ereignisse zählen am lokalen Starttag; exklusives DTEND verändert diesen Tag nicht.
- `days_until` ist die Differenz zwischen Abholtag und heutigem lokalem Datum: heute 0, morgen 1. Zustände spätestens zum lokalen Tageswechsel und nach Import/Regeländerung aktualisieren; Sommerzeit und Neustart beachten.
- MVP je Abfallart: Datumssensor `next_pickup` mit Geräteklasse `date`, numerischer Sensor `days_until` mit Einheit `d`; Ereignistitel als Attribut, soweit vorhanden. Die genaue Entity-ID vergibt Home Assistant; stabile Unique-IDs basieren auf Eintrags- und Abfallart-ID. Heute-/Morgen-Binärsensoren und eine kalenderweite Textanzeige sind in der Testversion bereits vorhanden; ein separater Namenssensor ist nicht implementiert.
- Kein passender Termin im vollständig ausgewerteten Zeitraum: Zustand `unknown`, nicht 0. Bei fehlender/unlesbarer Datei oder nicht vertrauenswürdigen Daten `unavailable`; Ursache diagnostizieren. Ein begrenzter Suchhorizont darf nicht als Beweis interpretiert werden, dass nie wieder ein Termin existiert; Horizont und erschöpfte Kalender erkennbar machen. Veraltete Dateien können nicht anhand des Alters allein als falsch gelten.
- Mehrere Ereignisse am selben Tag werden deterministisch behandelt; Duplikate anhand von UID und Wiederholungsinstanz erkennen, unterschiedliche Termine nicht allein wegen gleichen Titels zusammenführen. Ein fehlendes UID oder widersprüchliche Instanzen müssen explizit geprüft und entweder nachvollziehbar behandelt oder abgelehnt werden.

## Technisches Konzept und Risiken

- Implementierte Domain `abfallkalender` unter `custom_components/abfallkalender/`. Config Flow und Options Flow, Coordinator, getrennte Parser- und Matching-Module, Sensorplattform, Manifest und deutsche/englische Übersetzungen.
- **Technischer Spike vor Phase 2:** In einer realen Zielversion einen Datei-Selector im Custom-Integration-Config- und Options-Flow ausprobieren, einschließlich Rückgabewert, Zugriff, Lebensdauer, Dateigröße, Abbruch, Neustart und Backup. Home Assistant dokumentiert einen Datei-Selector und der lokale Kalender einen ICS-Upload; daraus folgt noch keine bestätigte vollständige Implementierung für diese Integration. Falls die GUI-Vorschau oder der Upload technisch nicht wie vorgesehen funktionieren, Ergebnis und möglichen unterstützten Ablauf dokumentieren, bevor das MVP angepasst wird.
- Die hochgeladene Datei serverseitig nach Inhalt validieren, Größe und Aufwände begrenzen; Dateinamen nicht als Pfad übernehmen. Unter einem eintragsspezifischen, in HA-Backups enthaltenen Konfigurationspfad speichern, außerhalb öffentlich ausgelieferter Verzeichnisse. Eine neue Datei zunächst temporär verarbeiten und erst nach vollständiger Validierung und Bestätigung atomar übernehmen. Keine Kalenderinhalte in Logs oder Diagnosen ausgeben. Backup, Berechtigungen und Bereinigung an der Zielinstallation verifizieren.
- Parserbibliothek und Version anhand unterstützter HA-Abhängigkeiten, Lizenz, Wartung und Tests auswählen. RRULE/RDATE, EXDATE, RECURRENCE-ID einschließlich verschobener und abgesagter Instanzen, Serienabbruch, Zeitzonen und ganztägige Termine prüfen. Nicht unterstützte oder mehrdeutige Konstrukte mit klarer Fehlermeldung behandeln statt falsche Daten zu liefern. Wiederholungen zeitlich und mengenmäßig begrenzen, um Speicher- und Laufzeitprobleme zu vermeiden.
- Datei-I/O und Parsing dürfen den Event Loop nicht blockieren. Aktualisierung zeitgesteuert und bei Konfigurationsänderung; keine unnötigen dauernden Datei-Lesezyklen. Setup/Unload, erneute Einrichtung und Migration von Config-Entry-Versionen einplanen.
- Mindestversion von HA und unterstützte Installationsarten anhand des Spikes festlegen und in CI und Dokumentation festhalten. GitLab ist das Quellrepository. Die manuelle Installation der Testversion ist dokumentiert; ein getestetes Release und ein Marketplace-Veröffentlichungsweg stehen noch aus. Siehe [Veröffentlichungswege](veroeffentlichung.md).

## Etappen und Abnahme

Die folgenden Etappen sind Ziel- und Abnahmekriterien, keine Aussage, dass alle Teilfunktionen bereits fehlen. Der Upload-Spike und Teile der Parser-, GUI- und Backup-Prüfungen sind abgeschlossen; den aktuellen Stand und die priorisierten Restarbeiten beschreiben die Abschnitte weiter unten.

### 1. Grundlagen und Machbarkeit

- Anonymisierte, lizenzrechtlich nutzbare ICS-Beispiele und erwartete Ergebnisse erstellen: Einmaltermine, ganztägig, mit Zeitzone, wiederkehrend, Ausnahmen, verschoben und abgesagt. Keine echten personenbezogenen Kalender einchecken.
- Upload-Spike und Parservergleich durchführen; Zielversion und unterstützte ICS-Teilmenge festlegen.
- **Abnahme:** Ergebnisse, Grenzen und Beispiele dokumentiert; GUI-Upload und sichere dauerhafte Speicherung auf einer Zielinstallation nachgewiesen oder offener Blocker dokumentiert.

### 2. Parser und Zuordnung

- Normalisierung, begrenzte Wiederholungsauflösung, Matching und Konflikterkennung implementieren.
- **Abnahme:** Automatisierte Tests für RRULE/RDATE/EXDATE, geänderte und abgesagte Instanzen, Zeitzonen und Sommerzeit, ganztägige und mehrtägige Termine, Duplikate, Fehler, Grenzwerte und Konflikte; keine falschen Treffer bei nicht unterstützten Daten.

### 3. Integration und GUI

- Einrichtung, Vorschau, Regelbearbeitung, atomaren Neuimport, Geräte und Sensoren implementieren.
- **Abnahme:** Einrichtung und Neuimport vollständig per GUI, Abbruch und ungültiger Import erhalten den alten Stand; Neustart und Backup/Wiederherstellung erhalten Daten, Zuordnung und IDs; mehrere Einträge und Entfernen funktionieren.

### 4. Qualität und Dokumentation

- Fehlerzustände und datensparsame Diagnosen, Tests mit unterstützten HA-Versionen und Installationsarten, CI sowie Installations-, Update- und Fehlerhilfe ergänzen.
- **Abnahme:** Fehlende, beschädigte, leere und erschöpfte Kalender sowie Tageswechsel zuverlässig behandelt; Tests und dokumentierte manuelle GUI-Prüfung bestanden.

### 5. Veröffentlichung und optionale Erweiterungen

- Release und Installationsweg vorbereiten; ggf. HACS-Voraussetzungen prüfen. Automationsbeispiele, Bilder und Versions-/Kompatibilitätsangaben nach tatsächlichem Verhalten ergänzen.
- Kalenderentitäten, automatische URL-Aktualisierung, Benachrichtigungen und Mehrfachzuordnung separat bewerten; sie sind keine MVP-Zusage.

## Offene Entscheidungen

- Konkrete Home-Assistant-Mindestversion, Bibliothek und unterstützte ICS-Konstrukte nach Spike.
- Umgang mit sehr weit entfernten Terminen, wenn ein begrenzter Horizont erschöpft ist; dabei `unknown` und einen erklärenden Status vorsehen.
- Öffentliches GitHub-Repository für den Marketplace, Rechte, Lizenz und Releaseprozess festlegen; siehe [Veröffentlichungswege](veroeffentlichung.md).

## Quellen

- [Home Assistant: Local Calendar](https://www.home-assistant.io/integrations/local_calendar/)
- [Home Assistant: Datei-Selector](https://contributors.home-assistant.io/design/components/selector/)
- [Home Assistant: Config Flows](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/)
- [Home Assistant: Kalender und Automationen](https://www.home-assistant.io/integrations/calendar/)
- [RFC 5545: iCalendar](https://www.rfc-editor.org/rfc/rfc5545)

## Erkenntnisse aus den bereitgestellten Kalendern (1. Dezember 2026)

Die Dateien unter `ics-files/` wurden anhand ihrer Struktur und Ereignisse untersucht. Sie sind reale, ortsbezogene Beispieldaten und enthalten Adressen; sie dürfen nicht als anonymisiert gelten. Keine Inhalte daraus ungeprüft in Logs, Diagnoseexporte, Screenshots oder öffentliche Beispiele übernehmen. Synthetische Fixtures ohne Adressen und echte URLs erstellen. Die bereitgestellten Dateien bleiben als Arbeitsgrundlage im Repository; die beabsichtigte Sichtbarkeit des Projekts und die Eignung zur Weitergabe vor einer Veröffentlichung prüfen.

| Datei | Ereignisse | Zeitraum | Erkannte Titel nach Trimmen |
| --- | ---: | --- | --- |
| `Kalender-2026.ics` | 8 | 02.12.–30.12.2026 | Biotonne 3, Papiertonne 1, Restmuell 2, Gelbe Tonne 2 |
| `Kalender-2027.ics` | 94 | 02.01.–31.12.2027 | Biotonne 26, Papiertonne 14, Restmuell 26, Problemstoffe 2, Gelbe Tonne 26 |

Die Dateien enthalten 100 ganztägige Einzelereignisse mit exklusivem Folgetag als `DTEND` und zwei zeitgebundene Problemstofftermine mit `TZID=Europe/Berlin` (17.06.2027, 11:30–14:00 Uhr; 16.11.2027, 15:30–18:30 Uhr). Die Ereignisse sind nicht chronologisch sortiert. Alle Titel haben ein nachgestelltes Leerzeichen, alle Ereignisse sind als `CONFIRMED` markiert und die UIDs sind innerhalb der jeweiligen Datei eindeutig. Es gibt keine mehrfach belegten Abholtage innerhalb einer Datei. `Europe/Berlin` ist als `VTIMEZONE` mit jährlichen Sommer-/Winterzeitregeln beschrieben; diese `RRULE`s gehören zur Zeitzone, nicht zu Abholterminen. Es gibt in den Ereignissen keine RRULE, RDATE, EXDATE oder RECURRENCE-ID. Beide Dateien enthalten Ort, Beschreibung und URL; 2027 variieren Ort und Beschreibung. Dateiweite Refresh-Hinweise sind vorhanden, begründen aber keine automatische URL-Abfrage. Diese zwei Exporte belegen weder das Verhalten anderer Gemeinden noch die Stabilität von UIDs über neue Exporte hinweg.

### Ursprünglich aus den Dateien abgeleitete Arbeitspakete

Diese Liste hält die damaligen Erkenntnisse fest; mehrere Dateien pro Eintrag, Normalisierung und Parserprüfungen sind inzwischen teilweise umgesetzt. Die aktuelle Priorisierung steht unter „Nächste Schritte und offene Prüfbereiche“.

1. **Jahreswechsel und Importmodell klären:** 2026 und 2027 liegen in getrennten Dateien, und die zusätzliche Kategorie `Problemstoffe` erscheint erst 2027. Ein reiner Ersatzimport kann kommende Termine aus der vorherigen Datei verlieren. Vor Implementierung entscheiden und im GUI-Prototyp nachweisen, ob mehrere Dateien pro Eintrag gleichzeitig unterstützt werden oder wie ein sicherer Übergang zwischen Jahresdateien erfolgt. Dabei doppelte/überlappende Exporte, entfernte Termine, Datenherkunft und das Ersetzen einer einzelnen Datei eindeutig regeln. Bestehende Regeln und IDs müssen erhalten bleiben; neue unzugeordnete Titel müssen sichtbar werden.
2. **Fixtures und Regressionen:** Anonymisierte synthetische Dateien mit denselben relevanten Eigenschaften erstellen: unsortierte Termine, Titel mit Leerzeichen, fünf Fraktionen einschließlich einer erst im Folgejahr auftretenden, ganztägige Termine, zeitgebundene Problemstofftermine, `VTIMEZONE`-RRULE und unterschiedliche Orte/Beschreibungen. Erwartete Werte pro Fraktion und Jahreswechsel schriftlich festlegen; die obigen echten Dateien nur lokal bzw. entsprechend ihrer Freigabe als zusätzliche Testdaten verwenden.
3. **Parser und Vorschau:** Sicherstellen, dass nur `VEVENT` als Abholung interpretiert wird, Zeitzonenregeln nicht als Abholserie zählen und `DTEND` bei Ganztagsterminen exklusiv bleibt. Titel normalisieren, Termine datumsbasiert sortieren und neue sowie unzugeordnete Titel in der Vorschau zeigen. Sonderabfälle nicht automatisch einer anderen Fraktion zuordnen.
4. **Datenschutz und Metadaten:** Ort, Beschreibung, URL und UID zunächst nicht in Sensorattribute, Logs oder Diagnoseexporte übernehmen; der Titel ist nur für die Zuordnung und gegebenenfalls das dokumentierte Sensorattribut nötig. Eine spätere Anzeige von Ort oder Hinweisen muss bewusst konfigurierbar und datensparsam sein.
5. **Weiterhin fehlende Testfälle:** Synthetische Serien, Ausnahmen, verschobene/abgesagte Instanzen, weitere zeitbehaftete Ereignisse und Zeitzonen, Mehrfachbelegungen und Überlappungen ergänzen. Die Beispieldateien allein können diese Abnahmekriterien nicht verifizieren.

## Entwicklungsstand (1. Dezember 2026)

- **Testinstanz und Speicher:** Einrichtung, erneuter Import, Abbruch, Konflikt- und Fehleranzeigen sowie ein Neustart und das Entfernen eines Eintrags wurden für den Speicherprototyp geprüft. Das native Backup wurde in einer isolierten Instanz über den Home-Assistant-Dialog wiederhergestellt; die Testumgebung wurde danach entfernt.
- **Abholsensoren:** Die Sensoren des Speicherprototyps stimmen für die nächsten fünf Abfallarten mit den beiden Originalkalendern überein. Konfigurierbare Regeln und Gerätezuordnung fehlen noch; ein tatsächlich abgewarteter Tageswechsel ist offen.
- **Serien:** Der separate Serienprototyp unterstützt im begrenzten rollierenden Fenster unter anderem ganztägige Serien mit einzelnen Verschiebungen und Absagen sowie zeitgebundene Stammserien. GUI-Tests für Ersteinrichtung, weitere Datei, Fehlerfälle und eine synthetische zeitgebundene Serie waren erfolgreich. Drei Dateien und sechs Sensoren blieben vorhanden; die Problemstoff-Sensoren zeigten am 1. Dezember den 21. März 2027 und 110 Tage. Zeitgebundene Einzeländerungen und Bereichsausnahmen wie `THISANDFUTURE` werden weiterhin abgelehnt.
- **Qualität und Grenzen:** 63 Kerntests laufen mit beiden geprüften Bibliotheksversionen; isolierte HA-Prototyptests prüfen unter anderem Imports, Sensoren und Fehlerverhalten. Ein echter Tageswechsel, die freie Regelkonfiguration und Tests der späteren vollständigen Integration stehen noch aus. Die Dateiverwaltung ist implementiert und wurde mit synthetischen Dateien automatisiert sowie laut Nutzerrückmeldung manuell erfolgreich geprüft. Details: [Entwicklung](entwicklung.md), [Wiederholungen](wiederholungen.md) und [Upload-Testprotokoll](upload-spike.md).

## Nächste Schritte und offene Prüfbereiche

Die Reihenfolge priorisiert ein vorzeigbares, nutzbares erstes Release bei begrenztem manuellem Testaufwand:

**Stand zur Fortsetzung:** Die Dateiverwaltung wurde auf der Testinstanz installiert und laut Nutzer erfolgreich manuell geprüft. Das Integrationsicon verwendet `ak_logo_3.png`. Als Nächstes Update und Wiederherstellung der vollständigen Integration sowie die Vorbereitung einer datenschutzgeprüften Vorabversion angehen. Die manuellen Tests weiterhin auf notwendige abschließende Prüfungen begrenzen; vorher selbstständig testen. Die vorhandenen ICS-Dateien und ihre Historie enthalten persönliche Daten und dürfen nicht ungeprüft veröffentlicht werden.

1. **Karte und Bedienung absichern:** In der Testinstanz die reale Anzeige der frei konfigurierbaren Karte einschließlich mehrerer Tonnen, Zustandswechsel und fehlender Grafik prüfen; die neun simulierten Kartentests ergänzen, nicht ersetzen, diese Sichtprüfung. Ein kompakter Test im Browser und gegebenenfalls in der Companion-App genügt zunächst.
2. **Dateilebenszyklus:** Austausch und Entfernen einzelner Jahresdateien sind implementiert und mit synthetischen Daten automatisiert sowie laut Nutzerrückmeldung manuell geprüft; die letzte Datei bleibt geschützt. Update und Wiederherstellung der vollständigen Integration bleiben zu prüfen.
3. **Zuverlässigkeit für eine Vorabversion:** Den tatsächlichen Tageswechsel und die Zeitzone, `unknown`/`unavailable`, Einrichtungs- und Updatepfad sowie Backup und Wiederherstellung mit der aktuellen Integration prüfen. Die wesentlichen Abläufe automatisieren; manuelle Prüfungen auf die verbleibenden UI- und Restore-Fragen begrenzen.
4. **Regel- und Zuordnungskonzept:** Beurteilen, ob die automatische Gruppierung nach Titeln für das erste Release genügt; später bei Bedarf mehrere Titel einer Abfallart zuordnen und Umbenennungen sowie stabile IDs unterstützen. Die Zuordnung von Tonnengrafiken existiert bereits.
5. **Veröffentlichung vorbereiten:** Rechte und Lizenz klären, eine datenschutzgeprüfte öffentliche Historie ohne reale ICS-Daten aufbauen, dokumentierten Installations- und Updateweg testen sowie Marketplace-/HACS-Validierung und hassfest in CI ergänzen. Ein öffentliches GitHub-Repository und ein Marketplace-Release sind empfohlen, aber noch nicht eingerichtet. Einzelheiten und Entscheidungen: [Veröffentlichungswege](veroeffentlichung.md).

Die Testversion bietet pro Kalender vier übergreifende Entitäten, Tonnengrafiken und eine optionale Dashboard-Karte. Die [Bedienungsanleitung](bedienungsanleitung.md) beschreibt die Einrichtung. Erweiterte Serienfälle, automatische URL-Aktualisierung und eine Kalenderentität bleiben spätere Themen; nicht unterstützte Fälle müssen weiterhin zuverlässig abgelehnt werden.
