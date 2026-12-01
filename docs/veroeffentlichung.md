# Veröffentlichung für andere Nutzer

Stand: 1. Dezember 2026. Dieses Dokument beschreibt eine Empfehlung und offene Arbeiten; es wurde noch kein öffentliches Release oder Marketplace-Eintrag erstellt.

## Empfehlung

GitLab bleibt das Entwicklungsrepository. Für die spätere einfache Installation empfehlen wir ein **separates, geprüftes öffentliches GitHub-Repository** für die Integration und den Home-Assistant-Marketplace ab 2026.11. Zuerst eine kleine Vorabversion an eine begrenzte Gruppe verteilen, danach die Aufnahme in den Marketplace-Katalog prüfen. Solange dieser Weg nicht eingerichtet und getestet ist, bleibt das manuelle Kopieren von `custom_components/abfallkalender` ein dokumentierter Testweg ohne automatisierte Updates.

Die Projektgrafiken wurden nach Angabe des Nutzers von ihm mit ChatGPT anhand eigener Prompts erzeugt. Laut [OpenAI-Hilfe zu ChatGPT-Ausgaben](https://help.openai.com/en/articles/6783457-chatgpt-for-content-creation) kann der Nutzer seine Ausgaben vorbehaltlich der geltenden Bedingungen auch kommerziell verwenden. Die Herkunft klärt nicht automatisch mögliche Rechte Dritter oder die Lizenz für die Weitergabe; diese Punkte bleiben vor der Veröffentlichung zu prüfen.

Home Assistant 2026.11 ersetzt HACS durch den Marketplace. Über **Aus Link hinzufügen** können Nutzer ein öffentliches GitHub-Repository hinzufügen; dafür ist eine GitHub-Verbindung in Home Assistant erforderlich. Der Marketplace-Katalog bietet eine einfachere Auffindbarkeit, erfordert aber eine gesonderte Aufnahme. Für ältere Home-Assistant-Versionen wäre HACS separat zu prüfen; wir behaupten derzeit keine Kompatibilität. Quellen: [Home Assistant 2026.11](https://www.home-assistant.io/blog/2026/11/04/release-202611/), [Marketplace](https://www.home-assistant.io/integrations/marketplace/).

GitLab wird beim dokumentierten Weg „Aus Link hinzufügen“ nicht als Repository-Quelle genannt. Ein direkter GitLab-Installationsweg ist daher nicht zugesagt. Ein eigener GitLab-Release mit ZIP wäre zusätzlich als manueller Download möglich, müsste aber separat getestet und erklärt werden und bietet nicht automatisch Marketplace-Updates.

## Voraussetzungen vor einer Veröffentlichung

1. **Datenschutz und Rechte:** `ics-files/` enthält reale Adressangaben; auch die Git-Historie und frühere Commits sind betroffen. Keine ungeprüfte Spiegelung des bestehenden Repositories und keine Veröffentlichung seiner Historie. Einen neuen öffentlichen Verlauf aus ausdrücklich freigegebenen Dateien aufbauen und auf personenbezogene Daten, Zugangsdaten, interne Infrastrukturangaben und unerwünschte Metadaten prüfen. Lizenz und Nutzungsrechte für Code, Logos, Tonnengrafiken und sonstige Inhalte klären. Synthetische Beispiele verwenden.
2. **Veröffentlichungsumfang:** Integration einschließlich `brand/`, Dashboard-JavaScript und Grafiken unter `custom_components/abfallkalender/` bereitstellen. Testdaten, Experimente und betriebsinterne Testinstanzdokumentation gehören nur nach ausdrücklicher Prüfung in ein öffentliches Paket. Die bestehende Karte benötigt derzeit eine einmalig registrierte Dashboard-Ressource; ein vollständiger Installations-, Update- und Entfernungsablauf ist zu prüfen.
3. **Kompatibilität und Stabilität:** Mindestversion und unterstützte Installationsarten anhand tatsächlicher Tests festlegen. Sicheren Austausch einzelner Jahresdateien, Zustände bei fehlenden Daten sowie Upgrade, Neustart und Backup/Wiederherstellung der aktuellen Integration prüfen. Die bestehende Testinstanz allein belegt keine allgemeine Kompatibilität.
4. **Repository vorbereiten:** Öffentliches GitHub-Repository mit genau einer Integration unter `custom_components/abfallkalender/`, `README.md` und `hacs.json` anlegen. Das Integrationsmanifest benötigt unter anderem `domain`, `version`, `documentation`, `issue_tracker`, `codeowners` und `name`. Aktuell fehlen `hacs.json` und `issue_tracker`; die Codeowner-Angabe ist leer und muss für die Veröffentlichung geprüft werden. Einen erreichbaren Issue-Tracker und einen verantwortlichen Maintainer festlegen. Quelle: [Marketplace-Repositorystruktur](https://contributors.home-assistant.io/marketplace/reference/repository-structure/).
5. **Qualität und Releases:** Automatisierte Kern- und Kartentests um HA-Integrationstests erweitern; HACS-/Marketplace-Validierung und hassfest in CI ausführen. Version im Manifest und Release-Tag abstimmen; Release Notes, Update- und Rückrollverfahren dokumentieren. Eine Mindestversion kann bei Releases in `hacs.json` angegeben werden. Quellen: [Releases und Updates](https://contributors.home-assistant.io/marketplace/guides/releases/), [Katalogaufnahme](https://contributors.home-assistant.io/marketplace/guides/catalog/).
6. **Katalog erst nach Vorabversion:** Für eine Katalogaufnahme werden unter anderem bestandene HACS-Validierung und hassfest, ein veröffentlichtes GitHub-Release sowie Repository-Beschreibung, Topics und aktivierte Issues benötigt. Die tatsächliche Aufnahme ist eine Entscheidung der zuständigen Maintainer, keine Zusage dieses Projekts.

## Offene Entscheidungen

- Welche Lizenz soll für Code und die mit ChatGPT erzeugten Grafiken bei der Weitergabe gelten; sind Rechte Dritter betroffen?
- Wer betreibt das öffentliche GitHub-Repository und wie werden freigegebene Änderungen aus GitLab dorthin übertragen?
- Welche Home-Assistant-Versionen und Installationsarten werden nach Tests unterstützt?
- Soll die Dashboard-Karte zunächst weiterhin durch einmalige Ressourcenregistrierung eingebunden werden oder erhält sie einen verlässlich getesteten eigenen Bereitstellungsweg?
