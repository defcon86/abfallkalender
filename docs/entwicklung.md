# Entwicklung und Qualitätssicherung

Das Projekt befindet sich in der Planung. Es gibt noch keinen Integrationscode, keine Testumgebung und keine ausführbaren Testbefehle. Der [Projektplan](projektplan.md) definiert Umfang und Abnahmekriterien.

## Erste Arbeitsschritte

1. Upload in Config- und Options-Flow auf einer dokumentierten Home-Assistant-Zielversion praktisch prüfen. Ergebnis, Grenzen und Umgang mit temporären Dateien festhalten.
2. Anonymisierte, selbst erstellte ICS-Fixtures samt erwarteten Ergebnissen und Parservergleich dokumentieren.
3. Mindestversion, Parserbibliothek und unterstützte ICS-Teilmenge festlegen; erst danach Implementierung und reproduzierbare Testumgebung ergänzen.

## Prüfstrategie

Parser und Zuordnung isoliert testen, insbesondere Wiederholungen, Ausnahmen, Zeitzonen, Tageswechsel, Konflikte und beschädigte Eingaben. Integrationstests sollen Config- und Options-Flow, stabile IDs, Fehlerzustände und den Lebenszyklus einschließlich Abbruch, Neustart und Entfernen prüfen. Zusätzlich Upload, Neuimport und Wiederherstellung aus Backup auf unterstützten HA-Installationen manuell prüfen. CI und konkrete Befehle mit dem ersten ausführbaren Code ergänzen.

Testdaten müssen künstlich oder zuverlässig anonymisiert und zur Weitergabe geeignet sein. Keine Zugangs- oder personenbezogenen Daten in Repository, Testausgaben und Issues übernehmen. Probleme sollten eine anonymisierte Reproduktion, die HA-Version und das erwartete sowie beobachtete Verhalten enthalten.

## Vorliegende Jahresdateien

Die Auswertung und die daraus folgenden Aufgaben stehen im [Projektplan](projektplan.md#erkenntnisse-aus-den-bereitgestellten-kalendern-1-dezember-2026). Die echten Dateien unter `ics-files/` enthalten Adressen und sind keine anonymisierten Fixtures. Für automatisierte, weitergebbare Tests zuerst synthetische Beispiele erstellen; Kalenderinhalte nicht in Testlogs ausgeben.
