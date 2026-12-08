# Veröffentlichung für andere Nutzer

Stand: 8. Dezember 2026. Das öffentliche GitHub-Repository ist auf `main` für die Marketplace-Installation per Link vorbereitet. Die frühere Vorabversion 0.1.0 stammt aus der Zeit vor dieser Unterstützung. Die Aufnahme in den Marketplace-Katalog steht aus.

## Empfehlung

Das [GitHub-Repository](https://github.com/defcon86/abfallkalender) ist öffentlich. Der lokale Entwicklungsbranch verfolgt GitHub. GitLab bleibt als weiterer Remote erhalten. Die [Bedienungsanleitung](../../docs/bedienungsanleitung.md#über-den-marketplace-installieren) beschreibt die Installation per Link und das manuelle Kopieren von `custom_components/abfallkalender`.

defcon86 hat die eigenen Tonnengrafiken und Logos mit KI-Unterstützung erstellt und unter CC BY 4.0 gestellt. Die betroffenen Dateien und die Namensnennung sind in der [Bildlizenz](../../custom_components/abfallkalender/ASSETS-LICENSE.md) dokumentiert.

Home Assistant 2026.11 ersetzt HACS durch den Marketplace. Über **Aus Link hinzufügen** können Nutzer ein öffentliches GitHub-Repository hinzufügen; dafür ist eine GitHub-Verbindung in Home Assistant erforderlich. Der Marketplace-Katalog bietet eine einfachere Auffindbarkeit, erfordert aber eine gesonderte Aufnahme. Für ältere Home-Assistant-Versionen wäre HACS separat zu prüfen; wir behaupten derzeit keine Kompatibilität. Quellen: [Home Assistant 2026.11](https://www.home-assistant.io/blog/2026/11/04/release-202611/), [Marketplace](https://www.home-assistant.io/integrations/marketplace/).

GitLab wird beim dokumentierten Weg „Aus Link hinzufügen“ nicht als Repository-Quelle genannt. Ein direkter GitLab-Installationsweg ist daher nicht zugesagt. Ein eigener GitLab-Release mit ZIP wäre zusätzlich als manueller Download möglich, müsste aber separat getestet und erklärt werden und bietet nicht automatisch Marketplace-Updates.

## Voraussetzungen vor einer Veröffentlichung

1. **Datenschutz und Rechte.** Der frühere lokale Ordner `ics-files/` mit persönlichen Kalenderdateien wurde entfernt und bleibt von Git ausgeschlossen. Die erreichbare Historie wurde um die bekannten Kalenderdateien, Adressen der Testinfrastruktur und die E-Mail-Adresse bereinigt. Alte Kopien oder serverseitig aufbewahrte Objekte können weiterhin existieren. Vor einer öffentlichen Freigabe Inhalt und Historie erneut auf personenbezogene Daten, Zugangsdaten, interne Infrastrukturangaben und unerwünschte Metadaten prüfen. Für den Projektcode gilt GPL-3.0-only. Für die bezeichneten Tonnengrafiken und Logos gilt CC BY 4.0. Synthetische Beispiele verwenden.
2. **Veröffentlichungsumfang:** Integration einschließlich `brand/`, Dashboard-JavaScript und Grafiken unter `custom_components/abfallkalender/` bereitstellen. Testdaten, Experimente und betriebsinterne Testinstanzdokumentation gehören nur nach ausdrücklicher Prüfung in ein öffentliches Paket. Die Integration registriert ihre Kartenressource im Speichermodus automatisch; der vollständige Installations-, Update- und Entfernungsablauf bleibt Teil des Veröffentlichungstests.
3. **Kompatibilität und Stabilität:** Mindestversion und unterstützte Installationsarten anhand tatsächlicher Tests festlegen. Sicheren Austausch einzelner Jahresdateien, Zustände bei fehlenden Daten sowie Upgrade und Neustart der aktuellen Integration prüfen. Backup und Wiederherstellung wurden laut Nutzer erfolgreich geprüft; nähere Details liegen nicht vor. Die bestehende Testinstanz allein belegt keine allgemeine Kompatibilität.
4. **Repository vorbereiten.** Für die Installation per Link liegen `README.md` und `hacs.json` im Repository-Stamm. Die Integration liegt unter `custom_components/abfallkalender/`. Ihr Manifest nennt den GitHub-Issue-Tracker und `@defcon86` als Codeowner. [Marketplace-Repositorystruktur](https://contributors.home-assistant.io/marketplace/reference/repository-structure/)
5. **Qualität und Releases:** Automatisierte Kern- und Kartentests um HA-Integrationstests erweitern; HACS-/Marketplace-Validierung und hassfest in CI ausführen. Version im Manifest und Release-Tag abstimmen; Release Notes, Update- und Rückrollverfahren dokumentieren. Eine Mindestversion kann bei Releases in `hacs.json` angegeben werden. Quellen: [Releases und Updates](https://contributors.home-assistant.io/marketplace/guides/releases/), [Katalogaufnahme](https://contributors.home-assistant.io/marketplace/guides/catalog/).
6. **Katalog erst nach Vorabversion:** Für eine Katalogaufnahme werden unter anderem bestandene HACS-Validierung und hassfest, ein veröffentlichtes GitHub-Release sowie Repository-Beschreibung, Topics und aktivierte Issues benötigt. Die tatsächliche Aufnahme ist eine Entscheidung der zuständigen Maintainer, keine Zusage dieses Projekts.

## Offene Entscheidungen

- Welche Home-Assistant-Versionen und Installationsarten werden nach Tests unterstützt?
