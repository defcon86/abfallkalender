# Projektplan: Abfallkalender für Home Assistant

Stand: 1. Dezember 2026 · Status: frühe Entwicklung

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

## Erkenntnisse aus den bereitgestellten Kalendern (1. Dezember 2026)

Die Dateien unter `ics-files/` wurden anhand ihrer Struktur und Ereignisse untersucht. Sie sind reale, ortsbezogene Beispieldaten und enthalten Adressen; sie dürfen nicht als anonymisiert gelten. Keine Inhalte daraus ungeprüft in Logs, Diagnoseexporte, Screenshots oder öffentliche Beispiele übernehmen. Synthetische Fixtures ohne Adressen und echte URLs erstellen. Die bereitgestellten Dateien bleiben als Arbeitsgrundlage im Repository; die beabsichtigte Sichtbarkeit des Projekts und die Eignung zur Weitergabe vor einer Veröffentlichung prüfen.

| Datei | Ereignisse | Zeitraum | Erkannte Titel nach Trimmen |
| --- | ---: | --- | --- |
| `Kalender-2026.ics` | 8 | 02.12.–30.12.2026 | Biotonne 3, Papiertonne 1, Restmuell 2, Gelbe Tonne 2 |
| `Kalender-2027.ics` | 94 | 02.01.–31.12.2027 | Biotonne 26, Papiertonne 14, Restmuell 26, Problemstoffe 2, Gelbe Tonne 26 |

Die Dateien enthalten 100 ganztägige Einzelereignisse mit exklusivem Folgetag als `DTEND` und zwei zeitgebundene Problemstofftermine mit `TZID=Europe/Berlin` (17.06.2027, 11:30–14:00 Uhr; 16.11.2027, 15:30–18:30 Uhr). Die Ereignisse sind nicht chronologisch sortiert. Alle Titel haben ein nachgestelltes Leerzeichen, alle Ereignisse sind als `CONFIRMED` markiert und die UIDs sind innerhalb der jeweiligen Datei eindeutig. Es gibt keine mehrfach belegten Abholtage innerhalb einer Datei. `Europe/Berlin` ist als `VTIMEZONE` mit jährlichen Sommer-/Winterzeitregeln beschrieben; diese `RRULE`s gehören zur Zeitzone, nicht zu Abholterminen. Es gibt in den Ereignissen keine RRULE, RDATE, EXDATE oder RECURRENCE-ID. Beide Dateien enthalten Ort, Beschreibung und URL; 2027 variieren Ort und Beschreibung. Dateiweite Refresh-Hinweise sind vorhanden, begründen aber keine automatische URL-Abfrage. Diese zwei Exporte belegen weder das Verhalten anderer Gemeinden noch die Stabilität von UIDs über neue Exporte hinweg.

### Daraus abgeleitete nächste Schritte

1. **Jahreswechsel und Importmodell klären:** 2026 und 2027 liegen in getrennten Dateien, und die zusätzliche Kategorie `Problemstoffe` erscheint erst 2027. Ein reiner Ersatzimport kann kommende Termine aus der vorherigen Datei verlieren. Vor Implementierung entscheiden und im GUI-Prototyp nachweisen, ob mehrere Dateien pro Eintrag gleichzeitig unterstützt werden oder wie ein sicherer Übergang zwischen Jahresdateien erfolgt. Dabei doppelte/überlappende Exporte, entfernte Termine, Datenherkunft und das Ersetzen einer einzelnen Datei eindeutig regeln. Bestehende Regeln und IDs müssen erhalten bleiben; neue unzugeordnete Titel müssen sichtbar werden.
2. **Fixtures und Regressionen:** Anonymisierte synthetische Dateien mit denselben relevanten Eigenschaften erstellen: unsortierte Termine, Titel mit Leerzeichen, fünf Fraktionen einschließlich einer erst im Folgejahr auftretenden, ganztägige Termine, zeitgebundene Problemstofftermine, `VTIMEZONE`-RRULE und unterschiedliche Orte/Beschreibungen. Erwartete Werte pro Fraktion und Jahreswechsel schriftlich festlegen; die obigen echten Dateien nur lokal bzw. entsprechend ihrer Freigabe als zusätzliche Testdaten verwenden.
3. **Parser und Vorschau:** Sicherstellen, dass nur `VEVENT` als Abholung interpretiert wird, Zeitzonenregeln nicht als Abholserie zählen und `DTEND` bei Ganztagsterminen exklusiv bleibt. Titel normalisieren, Termine datumsbasiert sortieren und neue sowie unzugeordnete Titel in der Vorschau zeigen. Sonderabfälle nicht automatisch einer anderen Fraktion zuordnen.
4. **Datenschutz und Metadaten:** Ort, Beschreibung, URL und UID zunächst nicht in Sensorattribute, Logs oder Diagnoseexporte übernehmen; der Titel ist nur für die Zuordnung und gegebenenfalls das dokumentierte Sensorattribut nötig. Eine spätere Anzeige von Ort oder Hinweisen muss bewusst konfigurierbar und datensparsam sein.
5. **Weiterhin fehlende Testfälle:** Synthetische Serien, Ausnahmen, verschobene/abgesagte Instanzen, weitere zeitbehaftete Ereignisse und Zeitzonen, Mehrfachbelegungen und Überlappungen ergänzen. Die Beispieldateien allein können diese Abnahmekriterien nicht verifizieren.

## Entwicklungsstand

Ein experimenteller, separat testbarer Kern für Einzelereignisse und Regelzuordnung ist vorhanden. Beide bereitgestellten Jahresdateien wurden lokal erfolgreich eingelesen. Wiederholungen werden noch abgelehnt; Upload-Spike, mehrere Dateien pro Eintrag, vollständige ICS-Unterstützung und Home-Assistant-Integration stehen aus. Details und Testbefehle: [Entwicklung](entwicklung.md).

Der Upload-Spike wurde auf Home Assistant 2026.11.3 mit einer isolierten Testintegration begonnen: Zwei GUI-Uploads funktionierten, eine beschädigte Datei wurde nach Nutzerrückmeldung abgelehnt. Details und noch offene Prüfungen: [Upload-Vorprüfung](upload-spike.md). Der Prototyp speichert nur die Ereignisanzahl und ersetzt nicht den produktiven Import.

Nach Nutzertest funktionieren im Upload-Prototyp auch die Neukonfiguration mit einer anderen ICS-Datei und der Abbruch in der Vorschau. Persistenz, Backup und produktive Dateiübernahme bleiben zu prüfen; der Prototyp speichert keine Kalenderdatei.

Ein experimenteller Speicherkern kann mehrere Jahresdateien getrennt halten und nach expliziter Bestätigung atomar ersetzen. Identische UIDs werden zusammengeführt, widersprüchliche UID-Inhalte abgelehnt. Er ist noch nicht in Home Assistant eingebunden; Serialisierung gleichzeitiger Änderungen, Datenschutz/Berechtigungen, Entfernen und Backup/Wiederherstellung müssen bei der Integration überprüft werden. Wiederholungen bleiben weiterhin nicht unterstützt.

Ein separater Home-Assistant-Speicherprototyp ist in der Testinstanz installiert und technisch mit synthetischen Daten geprüft. Bestätigter GUI-Import, zusätzlicher Import, Neustart, Entfernen und Backup sind noch nicht vollständig getestet; er ist keine produktive Integration. Siehe [Upload-Vorprüfung](upload-spike.md).

Für den Speicherprototyp wurden Einrichtung und Hinzufügen einer zweiten Datei vom Nutzer über die GUI bestätigt; zwei Dateien liegen im eintragsspezifischen Speicher. Neustart, Entfernen und Backup/Wiederherstellung bleiben zu prüfen.

Beim Speicherprototyp blieb ein bestehender Eintrag laut Nutzertest nach einem HA-Neustart sichtbar; ein weiterer ICS-Upload gelang. Die Dateien waren danach auf dem Datenträger vorhanden. Das fachliche erneute Einlesen aller Bestandsdateien nach Neustart sowie Backup/Wiederherstellung und Entfernen sind weiterhin offen.

Die gespeicherten Testkalender wurden nach Neustart erfolgreich eingelesen (102 beziehungsweise 12 eindeutige Termine). Der Speicherprototyp lädt nun beim Start und bietet je Eintrag einen Diagnosesensor für die Anzahl. Das Aktualisieren dieses Sensors nach weiterem Upload, Entfernen und Backup/Wiederherstellung bleiben praktisch zu prüfen.

Die Aktualisierung des Diagnosesensors nach einem weiteren Import ist laut Nutzertest bestätigt: Der Zähler stieg auf 13. Entfernen eines Eintrags und Backup/Wiederherstellung sind weiterhin offen.

Das Entfernen eines Speicherprototyp-Eintrags wurde getestet: Sein Verzeichnis wurde entfernt, der andere Eintrag und seine zwei ICS-Dateien blieben erhalten. Backup und Wiederherstellung sind noch nicht geprüft.

Eine isolierte TAR-Sicherung und Wiederherstellung der beiden Kalenderdateien lieferte dieselben 102 Termine. Das ist noch kein Test der Home-Assistant-Backup-/Restore-Funktion einschließlich Config Entries und Entitäten. Die Löschfunktion wurde zusätzlich isoliert mit zwei synthetischen Einträgen geprüft.

Der Speicherprototyp zeigt jetzt je normalisiertem Ereignistitel versuchsweise einen Datums- und einen Tage-bis-Sensor. Erste Zustände wurden anhand der Testdateien geprüft. Konfigurierbare Regeln, Gerätezuordnung und vollständige Behandlung wiederkehrender Termine bleiben offen; der Prototyp ist keine fertige Integration.

Für die experimentellen HA-Sensoren gibt es automatisierte Tests in der Testcontainer-Pythonumgebung: Tagesgrenzen, Jahreswechsel, Sommerzeit als Kalenderdifferenz sowie Registrierung und Aufruf des Mitternachts-Callbacks. Ein echter abgewarteter Tageswechsel bleibt als Integrationstest offen.

Der Speicher- und Uploadprototyp ist zusätzlich mit synthetischen Flow- und Lebenszyklustests gegen die HA-Pythonumgebung geprüft. Das native HA-Backup und dessen Wiederherstellung in einer separaten Instanz bleiben als nächster manueller Prüfpunkt offen; Details im [Testprotokoll](upload-spike.md).

Ein verschlüsseltes natives Home-Assistant-Backup wurde mit SecureTar isoliert entpackt und daraus eine netzwerkisolierte Prüfinstanz gestartet. Config Entry, zwei Kalenderdateien, 102 Termine und die Abholsensoren waren vorhanden. Prüfinstanz und extrahierte Kopie wurden entfernt. Der Home-Assistant-Restore-Dialog selbst wurde dabei nicht getestet; siehe [Testprotokoll](upload-spike.md).

Die in Home Assistant 2026.11.3 vorhandene Bibliothek `ical` wurde mit synthetischen Serien getestet. RRULE/EXDATE, eine verschobene und eine abgesagte Instanz sowie ein Sommerzeitwechsel funktionierten in den Beispielen; ein RDATE-Fall lässt DTSTART in der Timeline aus und ist als erwarteter Fehlschlag dokumentiert. Details: [Wiederholungen](wiederholungen.md). Eine produktive Serienunterstützung bleibt offen.

Weitere Bibliothekstests zeigen für `ical==14.3.1` eine Einschränkung bei `RANGE=THISANDFUTURE`; außerdem wurde eine mögliche RDATE-Korrektur ausschließlich experimentell getestet. Zwei synthetische Fälle sind als erwartete Fehlschläge markiert. Wiederholungen bleiben im Parser gesperrt; Details und Grenzen stehen in [Wiederholungen](wiederholungen.md).

Eine separate experimentelle Funktion wertet eine begrenzte Teilmenge ganztägiger RRULE-/RDATE-/EXDATE-Serien in einem expliziten Zeitfenster aus. Sie ist noch nicht in den Parser oder die Testintegration eingebunden; Ausnahmen mit RECURRENCE-ID und zeitgebundene Serien bleiben ausgeschlossen. Details und offene Prüfungen: [Wiederholungen](wiederholungen.md).

Eine experimentelle Fensterabfrage verbindet Einzeltermine und die geprüfte Teilmenge ganztägiger Serien, ohne den laufenden Import zu verändern. Die Kerntests laufen auch mit den Abhängigkeitsversionen der HA-Testinstanz. Bestätigte parallele Imports desselben Eintrags werden im Speicherprototyp serialisiert und ein widersprüchlicher Import wird im isolierten Test abgewiesen. Serienausnahmen, rollierende Aktualisierung und produktiver Import bleiben offen.

Der experimentelle Fensterparser verarbeitet außerdem einzelne ganztägige Verschiebungen und Absagen mit RECURRENCE-ID und lehnt nicht unterstützte Bereichsausnahmen ab. Diese Funktion ist noch nicht mit Dateispeicher oder HA-Sensoren verbunden. Ein synthetischer Leistungslauf und Tests mit beiden Bibliotheksversionen sind in der Wiederholungsdokumentation beschrieben.

Ein experimenteller Mehrdatei-Fensterzugriff führt Serieninstanzen über UID und ursprünglichen Serientag zusammen. Unterschiedliche Definitionen derselben UID in verschiedenen Dateien werden vorsorglich abgelehnt; das Update-Modell muss diese Einschränkung später nutzbar auflösen. Der bestehende Home-Assistant-Prototyp verwendet diesen Zugriff noch nicht.

Der experimentelle Serienkern deckt zusätzlich Verschiebungen ab, deren ursprüngliche Instanz im Stamm per EXDATE ausgenommen ist. Unterschiedliche Definitionen derselben UID über mehrere Dateien hinweg werden vorläufig als Konflikt behandelt. Diese Verfahren sind noch nicht im laufenden Home-Assistant-Import aktiv.

Das native Home-Assistant-Backup wurde anschließend durch den Nutzer über den Restore-Dialog in einer isolierten Instanz wiederhergestellt. Der Eintrag, zwei Dateien, 102 Termine und neu aufgezeichnete Sensorwerte wurden erfolgreich geprüft. Die isolierte Restore-Umgebung wurde danach entfernt; die laufende Testinstanz und das Originalbackup blieben erhalten.
