# Abfallkalender for Home Assistant

[Deutsch](README.md) · **English**

<img src="entwicklung/ak_logo_2.png" alt="Abfallkalender logo" width="240">

**Abfallkalender shows your upcoming waste collections in Home Assistant.** Import an iCalendar (`.ics`) file from your waste collection provider. The integration groups events by title and creates sensors for each waste type. The included dashboard card shows the collection date, bin names, and optional bin graphics. It can show several bins collected on the same day.

![Abfallkalender card showing three bins collected on the same day](entwicklung/graphics/card.png)

*The Abfallkalender dashboard card in Home Assistant.*

The integration runs locally. Each import is a snapshot of the collection schedule. If your provider changes the dates, import an updated file.

**Project status.** Early test version, tested with Home Assistant Container 2026.11.3. The built-in Marketplace is available starting with Home Assistant 2026.11.

## What you need

- A running Home Assistant installation and administrator access.
- An `.ics` file with collection dates from your provider or another source. If your provider only publishes a PDF or a calendar link, obtain an `.ics` export first.

## Installation and setup

<!-- ha-marketplace:exclude-start -->

### Install from the Marketplace

[![Open Abfallkalender in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=defcon86&repository=abfallkalender&category=integration)

The button opens Abfallkalender in your Home Assistant Marketplace. Confirm adding the repository and connect GitHub if prompted. Select **Install**, restart Home Assistant, then set up the calendar under **Settings → Devices & services → Add integration**.

You can also open **Settings → Marketplace → Add from link** and enter `https://github.com/defcon86/abfallkalender`. [Step-by-step guide](docs/user-guide.en.md#install-from-the-marketplace)

<!-- ha-marketplace:exclude-end -->

### Install by copying the integration files

1. Download the [GitHub repository](https://github.com/defcon86/abfallkalender) as an archive and extract it.
2. Copy the full `custom_components/abfallkalender` folder into your Home Assistant configuration directory so it ends up at `custom_components/abfallkalender`. The configuration directory is often `/config`. Create `custom_components` if needed.
3. Restart Home Assistant. Go to **Settings → Devices & services → Add integration** and search for **Abfallkalender**.
4. Choose your `.ics` file, check the number of events in the preview, and confirm the import.
5. To assign bin graphics, open **Configure → Edit bin graphics** and edit all the bin assignments in one form.

Abfallkalender registers its dashboard card when you set up the calendar. Reload the dashboard and add the card in the editor. If you manage dashboard resources in YAML, see the [user guide](docs/user-guide.en.md#display-collections-on-a-dashboard).

## What the integration shows

Each calendar title, such as `Biotonne` (organic waste), gets a device with the next collection date and the number of days until collection. Each calendar also gets an overview and sensors for collections today and tomorrow. Variations in the spelling of a title can appear as separate waste types.

In the card editor, you can choose a period and layout for each card. The default is the next collection. You can also show today, today and tomorrow, today and the next later collection day, or seven days starting today. If the week is empty, the card can optionally show the next collection after it. [Card settings](docs/user-guide.en.md#included-abfallkalender-card)

Tap a bin in the dashboard card to mark it as ready at the curb with ✅. Tap again to clear the mark. Home Assistant saves it for that collection date and syncs it live across all open cards for the same calendar. [How to mark bins as ready](docs/user-guide.en.md#mark-a-bin-as-ready-for-collection)

The integration uses a rolling 730-day window and the time zone configured in Home Assistant. A sensor can show `unknown` or `unavailable` when the calendar data cannot establish whether a collection is scheduled. [Sensor behavior and troubleshooting](docs/user-guide.en.md#behavior-and-troubleshooting)

You can add annual files or replace a file with an updated copy. [Supported recurring events and limits](entwicklung/dokumentation/recurring-events.en.md)

## Documentation and feedback

- [User guide](docs/user-guide.en.md) for installation, setup, dashboards, file management, and troubleshooting.
- [Report an issue or suggest an improvement](https://github.com/defcon86/abfallkalender/issues).

## License

The project code is licensed under the [GNU General Public License Version 3.0](LICENSE) (GPL-3.0-only). Dependencies are subject to their own licenses.

The bin artwork and logos created by defcon86 are licensed under CC BY 4.0. [Artwork license and covered files](custom_components/abfallkalender/ASSETS-LICENSE.md)
