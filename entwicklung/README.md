# Entwicklungsressourcen

Dieser Ordner enthält Materialien für die Entwicklung und Prüfung. Die installierbare Home-Assistant-Integration liegt weiterhin unter `custom_components/abfallkalender` im Projektverzeichnis.

- `dokumentation/`: Projektplan, Entwicklungsanleitung, Testprotokolle und Veröffentlichungsvorbereitung.
- `tests/`: automatisierte Tests des experimentellen Kerns und der Dashboard-Karte.
- `waste_collection_core/`: eigenständiger experimenteller Parser- und Zuordnungskern. Die Integration enthält eine separate Kopie; Änderungen werden nicht automatisch übertragen.
- `experiments/`: frühere Prototypen, synthetische Kalender und Home-Assistant-Integrationstests.
- `deploy/`: Vorlagen für Test- und Restore-Instanzen. Die enthaltenen Adressen und Pfade sind Platzhalter und müssen an die eigene Umgebung angepasst werden.
- `graphics/` und `ak_logo_2.png`, `ak_logo_3.png`: Grafikquellen und Logoentwürfe. Die zur Laufzeit benötigten Grafiken liegen in der Integration.

Die Testbefehle und Voraussetzungen stehen in der [Entwicklungsdokumentation](dokumentation/entwicklung.md). `pyproject.toml` bleibt im Projektverzeichnis, damit sich die Python-Umgebung von dort aus installieren und testen lässt. Persönliche Kalenderdateien gehören nicht in dieses Verzeichnis oder ins Git-Repository.

Weitere Informationen stehen im [Projektplan](dokumentation/projektplan.md), im [Veröffentlichungsstand](dokumentation/veroeffentlichung.md) und in der Beschreibung der unterstützten [Wiederholungen](dokumentation/wiederholungen.md). Für den Projektcode gilt [GPL-3.0-only](../LICENSE). Die erfassten Tonnengrafiken und Logos stehen unter CC BY 4.0. [Bildlizenz](../custom_components/abfallkalender/ASSETS-LICENSE.md)
