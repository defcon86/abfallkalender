# Projektplan: Abfallkalender für Home Assistant

Stand: 1. Dezember 2026 · Status: Planung

## Bewertung und Ziel

Der ursprüngliche Entwurf beschreibt den Nutzen, die GUI und die wesentlichen ICS-Risiken gut. Vor der Implementierung fehlten insbesondere überprüfbare Festlegungen für Tagesgrenzen, Konflikte, begrenzte Wiederholungen, den Lebenszyklus eines Imports und den Umgang mit Fehlern. Diese sind unten ergänzt. Die Upload-Schnittstelle, die Parserwahl, die unterstützte Home-Assistant-Version und die Verteilung sind vor einer verbindlichen Zusage praktisch zu prüfen.

Geplant ist eine lokale Custom Integration, die eine vom Nutzer ausgewählte iCalendar-Datei einliest, Termine Abfallarten zuordnet und deren nächste Abholtage als Sensoren bereitstellt. Ein Import ist eine Momentaufnahme: Änderungen beim Entsorger erscheinen erst nach einem erneuten Import. Es gibt im MVP keine Netzabfrage, eigene Benachrichtigung, Kalenderentität oder Frontend-Karte. Automationen bleiben Sache von Home Assistant.

## Nutzerablauf und Umfang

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
- MVP je Abfallart: Datumssensor `next_pickup` mit Geräteklasse `date`, numerischer Sensor `days_until` mit Einheit `d`; Ereignistitel als Attribut, soweit vorhanden. Die genaue Entity-ID vergibt Home Assistant; stabile Unique-IDs basieren auf Eintrags- und Abfallart-ID. Ein separater Namenssensor und Heute-/Morgen-Binärsensoren sind spätere Optionen.
- Kein passender Termin im vollständig ausgewerteten Zeitraum: Zustand `unknown`, nicht 0. Bei fehlender/unlesbarer Datei oder nicht vertrauenswürdigen Daten `unavailable`; Ursache diagnostizieren. Ein begrenzter Suchhorizont darf nicht als Beweis interpretiert werden, dass nie wieder ein Termin existiert; Horizont und erschöpfte Kalender erkennbar machen. Veraltete Dateien können nicht anhand des Alters allein als falsch gelten.
- Mehrere Ereignisse am selben Tag werden deterministisch behandelt; Duplikate anhand von UID und Wiederholungsinstanz erkennen, unterschiedliche Termine nicht allein wegen gleichen Titels zusammenführen. Ein fehlendes UID oder widersprüchliche Instanzen müssen explizit geprüft und entweder nachvollziehbar behandelt oder abgelehnt werden.

## Technisches Konzept und Risiken

- Vorgesehene Domain `waste_collection` unter `custom_components/waste_collection/`, sofern bei der Implementierung kein Namenskonflikt besteht. Config Flow und Options Flow, Coordinator, getrennte Parser- und Matching-Module, Sensorplattform, Manifest und deutsche/englische Übersetzungen.
- **Technischer Spike vor Phase 2:** In einer realen Zielversion einen Datei-Selector im Custom-Integration-Config- und Options-Flow ausprobieren, einschließlich Rückgabewert, Zugriff, Lebensdauer, Dateigröße, Abbruch, Neustart und Backup. Home Assistant dokumentiert einen Datei-Selector und der lokale Kalender einen ICS-Upload; daraus folgt noch keine bestätigte vollständige Implementierung für diese Integration. Falls die GUI-Vorschau oder der Upload technisch nicht wie vorgesehen funktionieren, Ergebnis und möglichen unterstützten Ablauf dokumentieren, bevor das MVP angepasst wird.
- Die hochgeladene Datei serverseitig nach Inhalt validieren, Größe und Aufwände begrenzen; Dateinamen nicht als Pfad übernehmen. Unter einem eintragsspezifischen, in HA-Backups enthaltenen Konfigurationspfad speichern, außerhalb öffentlich ausgelieferter Verzeichnisse. Eine neue Datei zunächst temporär verarbeiten und erst nach vollständiger Validierung und Bestätigung atomar übernehmen. Keine Kalenderinhalte in Logs oder Diagnosen ausgeben. Backup, Berechtigungen und Bereinigung an der Zielinstallation verifizieren.
- Parserbibliothek und Version anhand unterstützter HA-Abhängigkeiten, Lizenz, Wartung und Tests auswählen. RRULE/RDATE, EXDATE, RECURRENCE-ID einschließlich verschobener und abgesagter Instanzen, Serienabbruch, Zeitzonen und ganztägige Termine prüfen. Nicht unterstützte oder mehrdeutige Konstrukte mit klarer Fehlermeldung behandeln statt falsche Daten zu liefern. Wiederholungen zeitlich und mengenmäßig begrenzen, um Speicher- und Laufzeitprobleme zu vermeiden.
- Datei-I/O und Parsing dürfen den Event Loop nicht blockieren. Aktualisierung zeitgesteuert und bei Konfigurationsänderung; keine unnötigen dauernden Datei-Lesezyklen. Setup/Unload, erneute Einrichtung und Migration von Config-Entry-Versionen einplanen.
- Mindestversion von HA und unterstützte Installationsarten anhand des Spikes festlegen und in CI und Dokumentation festhalten. GitLab ist das Quellrepository; HACS-Verteilung und deren Voraussetzungen vor Zusage gesondert prüfen. Manuelle Installation erst dokumentieren, wenn ein installierbares Release existiert.

## Etappen und Abnahme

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
- HACS- oder anderer Veröffentlichungsweg; Lizenz und Releaseprozess festlegen.

## Quellen

- [Home Assistant: Local Calendar](https://www.home-assistant.io/integrations/local_calendar/)
- [Home Assistant: Datei-Selector](https://contributors.home-assistant.io/design/components/selector/)
- [Home Assistant: Config Flows](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/)
- [Home Assistant: Kalender und Automationen](https://www.home-assistant.io/integrations/calendar/)
- [RFC 5545: iCalendar](https://www.rfc-editor.org/rfc/rfc5545)
