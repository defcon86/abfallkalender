# Abfallkalender 0.4.0

## Deutsch

- Wähle pro Dashboard-Karte einen Zeitraum. Zur Auswahl stehen die nächste Abholung (Standard), heute, heute und morgen, heute und der nächste spätere Abholtag sowie die sieben Tage ab heute. In der Wochenansicht kannst du bei leerem Zeitraum optional die nächste bekannte Abholung anzeigen lassen.
- Wähle pro Karte zwischen automatischem, horizontalem, vertikalem und kompaktem Layout. Jede Tonne lässt sich für jeden angezeigten Abholtermin einzeln als bereitgestellt markieren.
- Der Sensor **Nächste Abholung gesamt** liefert im Attribut `vorschau` die bekannten Termine für heute und die folgenden sechs Tage sowie den ersten bekannten Abholtag nach heute, auch wenn dieser erst später liegt. Die bisherigen Attribute bleiben verfügbar. Bei unklarer Kalenderabdeckung zeigt die Karte einen Hinweis.

## English

- Choose a period for each dashboard card. The options are the next collection (default), today, today and tomorrow, today and the next later collection day, or seven days starting today. The seven-day view can optionally show the next known collection when the selected period is empty.
- Choose an automatic, horizontal, vertical or compact layout for each card. You can mark each bin as ready individually for each displayed collection date.
- The **Next collection overall** sensor exposes known dates for today and the following six days in its `vorschau` attribute. It also includes the first known collection day after today, even if it falls outside that window. Existing attributes remain available. The card displays a message when calendar coverage is uncertain.
