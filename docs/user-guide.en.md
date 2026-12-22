# Abfallkalender user guide

[Deutsch](bedienungsanleitung.md) · **English**

Abfallkalender reads local iCalendar files (`.ics`) and creates sensors for upcoming collections. If your collection provider changes the schedule, import an updated file.

This guide covers the early test version tested with Home Assistant Container 2026.11.3. The built-in Marketplace is available starting with Home Assistant 2026.11. Setup, options, the dashboard card, and its editor follow your Home Assistant profile language. Shared sensor names and display states follow the system language. Titles from the imported calendar and titles you enter are shown as supplied.

## What you need

- A running Home Assistant installation and administrator access.
- At least one `.ics` file with collection dates.
- For Marketplace installation, a GitHub connection in Home Assistant. For manual installation, access to the Home Assistant configuration directory.

## Install the integration

### Install from the Marketplace

1. Use the Marketplace button in the [README](../README.en.md#install-from-the-marketplace), or open **Settings → Marketplace → Add from link**.
2. If you enter the repository manually, use `https://github.com/defcon86/abfallkalender` and select **Add**. Connect GitHub if prompted. If Home Assistant asks for the type, select **Integration**.
3. Open **Abfallkalender**, choose **Install**, and use the current version offered. The `v0.1.0` pre-release dates from before Marketplace support.
4. Restart Home Assistant and [set up the calendar](#set-up-the-calendar).

The integration ships with a dashboard card that you can add after setting up the calendar. [Display collections on a dashboard](#display-collections-on-a-dashboard) · [Home Assistant documentation on custom repositories](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)

Home Assistant can use the icon shipped with Abfallkalender after installation. The Marketplace uses its central catalog for the icon shown before installation. [Home Assistant documentation on Marketplace icons](https://contributors.home-assistant.io/marketplace/guides/integrations/#brand-images)

### Install by copying the integration files

1. Download the [GitHub repository](https://github.com/defcon86/abfallkalender) as an archive and extract it.
2. Open your Home Assistant configuration directory. Within Home Assistant it is often called `/config` and usually contains `configuration.yaml`.
3. Create a `custom_components` folder if it is missing.
4. Copy the full `custom_components/abfallkalender` folder from the archive so that `/config/custom_components/abfallkalender/manifest.json` exists. Check for an extra nested `abfallkalender` directory if the integration fails to load.
5. Restart Home Assistant under **Settings → System → Restart**, then [set up the calendar](#set-up-the-calendar).

Choose the ICS file on the device where you have the Home Assistant interface open.

## Set up the calendar

1. Open **Settings → Devices & services**.
2. Choose **Add integration** and search for **Abfallkalender**.
3. Choose your `.ics` file. The integration checks the file locally.
4. The preview shows the number of events found in the current **730-day window**. Confirm to save the file. You can cancel at the preview.
5. Home Assistant creates devices and sensors for the event titles it recognizes. You can assign devices to a Home Assistant area for organizational purposes.

For example, a file with upcoming events named `Biotonne` (organic waste) and `Gelbe Tonne` (recycling) produces two devices. If they share a collection date, the overall collection sensor lists both.

The integration groups events by title, ignoring letter case and leading or trailing whitespace. For example, `Biotonne` and ` biotonne ` belong to one group. The grouping is fixed. Editing a title in the ICS file can create new devices and entities, while renaming a device in Home Assistant only changes its display name.

## Add another ICS file

1. Open **Settings → Devices & services → Abfallkalender**.
2. Select **Configure** for the calendar you want to update.
3. Select **Add an ICS file**, choose the file, and confirm the preview.

You can keep separate annual files in one calendar. If two files disagree about an event with the same UID, the integration rejects the import and keeps the existing schedule. Deleting the integration entry erases its stored files. Setting the calendar up again may create different entity IDs.

## Replace or remove a stored file

1. Open **Settings → Devices & services → Abfallkalender → Configure**.
2. Select **Replace an ICS file** or **Remove an ICS file**. Identify the file by its short identifier, date range in `YYYY-MM-DD` format, and event count in the current 730-day window. A `0` indicates an empty window. A dash indicates an unreadable file.
3. To replace a file, choose the original and the replacement file, then review and confirm the preview. If the replacement is invalid or contains a conflicting UID, the original stays in place.
4. To remove a file, select it and confirm. Other files and bin graphic assignments are kept. For the last file, replace it or remove the entire integration entry.

If a file changes or disappears between selection and confirmation, open the file picker again. The integration recalculates the schedule after a successful change. Entities for titles that disappear may still exist and show `unknown`. Graphic assignments are kept for the same normalized event title.

## Assign bin graphics

1. Open **Settings → Devices & services → Abfallkalender**, then choose **Configure** for the calendar.
2. Select **Edit bin graphics**. The form shows the titles in the current collection window and their assigned graphics.
3. Pick one of the ten color options or select **No graphic** to clear an assignment. Confirm once to save all changes together.

Each assignment belongs to one calendar and one event title. If a title changes in the calendar, assign a graphic to the new title. Both sensors for a title expose its bin graphic as an entity picture. Turn on **Show entity picture** in a tile card to display it. The overall collection sensor also lists the bin graphics in its `abholungen` attribute.

## Devices and entities

Each title recognized in the current window has a device with these entities.

| Entity | What it shows |
| --- | --- |
| **Next collection** | Next collection date for the waste type. |
| **Days until collection** | Whole calendar days until that collection. Today is `0` and tomorrow is `1`. |

Each integration entry also has a shared calendar device with these entities.

| Entity | What it shows |
| --- | --- |
| **Next collection overall** | Earliest collection date that can be determined across all waste types. |
| **Next collection display** | `Today`, `Tomorrow`, or the next date in `MM/DD/YYYY` format when the system language is English. |
| **Collection today** | Binary sensor that is on when a collection is known to take place today. |
| **Collection tomorrow** | Binary sensor that is on when a collection is known to take place tomorrow. |

The calendar-wide entities expose the affected event titles in `abfallarten` when their result is known. Collections on the same day appear together. A sensor in the `unknown` state may include a `hinweis` attribute explaining what to check.

The **Next collection overall** sensor exposes known collection days for today and the following six days in its `vorschau` attribute. The list also includes the first known collection day after today if it falls outside those seven days. Each entry contains an ISO date (`YYYY-MM-DD`) under `datum` and an `abholungen` list with one entry per bin. Each bin entry contains `name`, `bild` (image) and `bereit` (ready). The `vorschau_unbekannt` list contains ISO dates within the seven-day window for which the schedule is uncertain. The sensor state, `abfallarten` and `abholungen` still refer to the next collection day.

The display sensor also provides the ISO date in `abholdatum`. Its `hervorheben` attribute is `true` for today or tomorrow and `false` for later dates. The sensor is `unknown` when the next date cannot be determined and `unavailable` when the data is stale or could not be loaded. Use `abholdatum` or the binary sensors in automations that should continue to work across changes to the system language.

To show the display sensor's calendar icon in a tile, add **Next collection display** and enable **Show entity picture**. The icon is yellow for today or tomorrow and gray for later dates. You can also configure the tile in its code editor.

```yaml
type: tile
entity: sensor.abfallkalender_nachste_abholung_anzeige
show_entity_picture: true
```

Tile cards use the ordinary Home Assistant icon when the entity picture setting is off. Entity IDs can differ from these examples, especially if you have several calendars or have renamed an entity. Find yours under **Settings → Devices & services → Abfallkalender → Entities** or **Developer tools → States**. Open an entity to inspect its attributes.

## Display collections on a dashboard

### Included Abfallkalender card

By default, the card shows the next collection date and the bins collected that day, with graphics where assigned.

![Example Abfallkalender card showing three bins collected on the same day](../entwicklung/graphics/card.png)

When you set up the calendar, the integration registers the card under **Settings → Dashboards → Resources**, reusing an existing entry for the card if present. Reload Home Assistant in the browser. Edit the dashboard, choose **Add card**, and search for **Abfallkalender**. Select **Next collection overall** for the calendar you want, then save. A sensor may be preselected if its next date is already known.

In the card editor, set **Card title** and choose whether to show the title, date, bin graphic, and bin name using **Show title**, **Show date**, **Show graphic**, and **Show name**. All four are shown by default. Leave the title field empty to use the selected period as the title. The card formats dates for the profile language and uses the Home Assistant time zone to determine today and tomorrow.

Choose **Period** and **Layout** separately for each card. In the card’s YAML code editor, use `period` to choose which collections to display.

| Value | Collections shown |
| --- | --- |
| `next` (default) | Next collection day, including today if applicable |
| `today` | Today |
| `today_tomorrow` | Today and tomorrow |
| `today_next` | Today and the first collection day after today |
| `week` | Today and the following six days |

Selecting **Next 7 days** reveals **Show next collection if the week is empty** (`show_next_if_empty: true`). This option is off by default. If the next confirmed collection is ten days away, enabling the option shows that date with a note.

**Automatic** (`auto`, the default) adapts to the card width. **Side by side** (`horizontal`) lets you scroll sideways when needed. **Stacked** (`vertical`) places each day in its own section. **Compact list** (`compact`) uses smaller bin images.

For a compact weekly view, use this YAML example with your overall sensor’s entity ID.

```yaml
type: custom:abfallkalender-card
entity: sensor.abfallkalender_nachste_abholung_gesamt
period: week
layout: compact
show_next_if_empty: true
```

The calendar indicator turns yellow for a collection today or tomorrow and stays neutral for later dates. It is still visible when you hide the date. If the data is unclear or unavailable, the card displays a message. An empty preview alone does not confirm that there are no collections. For instructions on setting the bin images, see [Assign bin graphics](#assign-bin-graphics).

If you manage dashboard resources in YAML, add the resource to your existing `lovelace:` block in `configuration.yaml` and reload the dashboard resources. [Home Assistant documentation on dashboard resources](https://www.home-assistant.io/dashboards/dashboards/)

```yaml
lovelace:
  resource_mode: yaml
  resources:
    - url: /abfallkalender/abfallkalender-card.js
      type: module
```

#### Mark a bin as ready for collection

When a bin is at the curb, tap its graphic in **Abfallkalender**. A ✅ appears after its name. Tap again to clear it. If the bin has no visible graphic, tap its name. If the name is hidden, the ✅ appears below the graphic. The graphic stays in the same position as you toggle the mark.

You can mark each bin on each displayed collection date individually. Each mark applies to that bin and date. Home Assistant saves it and updates all open cards for the same calendar immediately, including on other devices. Marks survive page reloads and Home Assistant restarts. After upgrading to live sync, set any marks you previously saved in your browser again.

### Use standard cards

1. Open your dashboard and choose **Edit → Add card**.
2. Choose an **Entities** card or a **Tile** card for a single value.
3. Add entities such as **Next collection overall**, **Collection today**, **Collection tomorrow**, or the sensors for an individual waste type.

Binary sensors display **On** or **Off**. Open the entity to see the list of waste types in `abfallarten`.

### Show waste types in a Markdown card

Create a **Markdown** card and paste the following in its code editor. If your entity IDs differ, replace each ID in the `entity_id` list and its matching `set` expression.

```yaml
type: markdown
title: Waste collection
entity_id:
  - sensor.abfallkalender_nachste_abholung_gesamt
  - binary_sensor.abfallkalender_abholung_heute
  - binary_sensor.abfallkalender_abholung_morgen
content: |
  {% set next_id = 'sensor.abfallkalender_nachste_abholung_gesamt' %}
  {% set date = states(next_id) %}
  {% set types = state_attr(next_id, 'abfallarten') or [] %}
  {% if date in ['unknown', 'unavailable'] %}
  **Next collection:** Schedule unknown.
  {% else %}
  {% set parsed_date = strptime(date, '%Y-%m-%d', none) %}
  **Next collection:** {{ parsed_date.strftime('%d.%m.%Y') if parsed_date else date }}{% if types %} – {{ types | join(', ') }}{% endif %}
  {% endif %}

  {% set today_id = 'binary_sensor.abfallkalender_abholung_heute' %}
  {% set today = states(today_id) %}
  {% set today_types = state_attr(today_id, 'abfallarten') or [] %}
  {% if today == 'on' %}
  **Today:** {{ today_types | join(', ') if today_types else 'Waste type unknown' }}
  {% elif today == 'off' %}
  **Today:** No collection.
  {% else %}
  **Today:** Schedule unknown.
  {% endif %}

  {% set tomorrow_id = 'binary_sensor.abfallkalender_abholung_morgen' %}
  {% set tomorrow = states(tomorrow_id) %}
  {% set tomorrow_types = state_attr(tomorrow_id, 'abfallarten') or [] %}
  {% if tomorrow == 'on' %}
  **Tomorrow:** {{ tomorrow_types | join(', ') if tomorrow_types else 'Waste type unknown' }}
  {% elif tomorrow == 'off' %}
  **Tomorrow:** No collection.
  {% else %}
  **Tomorrow:** Schedule unknown.
  {% endif %}
```

This example shows dates in `DD.MM.YYYY` format. [Home Assistant documentation on Markdown cards and templates](https://www.home-assistant.io/dashboards/markdown/)

### Show the next bins with graphics in a Markdown card

First [assign bin graphics](#assign-bin-graphics). Create a **Markdown** card and paste the example below in its code editor. Replace the overall sensor's entity ID in both places if it differs in your installation.

```yaml
type: markdown
title: Next collection
entity_id:
  - sensor.abfallkalender_nachste_abholung_gesamt
content: |
  {% set sensor_id = 'sensor.abfallkalender_nachste_abholung_gesamt' %}
  {% set date = states(sensor_id) %}
  {% if date in ['unknown', 'unavailable'] %}
  Schedule unknown. Check the calendar data.
  {% else %}
  {% set parsed_date = strptime(date, '%Y-%m-%d', none) %}
  **{{ parsed_date.strftime('%d.%m.%Y') if parsed_date else date }}**

  {% for pickup in state_attr(sensor_id, 'abholungen') or [] %}
  {% if pickup.bild %}
  ![Bin]({{ pickup.bild }})
  {% endif %}
  **{{ pickup.name }}**

  {% endfor %}
  {% endif %}
```

The card updates the date and list of bins from the overall sensor. A bin with no assigned graphic appears by name.

## Update or remove the integration

For Marketplace installations, find available updates under **Settings → Updates**. Repositories added by link continue to use the GitHub connection. [Home Assistant documentation on Marketplace updates](https://www.home-assistant.io/integrations/marketplace/)

If you copied the files manually, back up your Home Assistant configuration first. Download the new version, replace the whole `custom_components/abfallkalender` folder, and restart Home Assistant. Check the sensors, bin graphics, and dashboard. Calendar files are stored separately in the Home Assistant configuration directory.

To remove a calendar, delete its entry under **Settings → Devices & services → Abfallkalender**. This deletes the ICS files stored for that calendar. When you delete the last entry, Abfallkalender removes the dashboard resource it registered automatically. Remove any manually added resources or dashboard cards as needed. Once you have removed all entries, you can delete `custom_components/abfallkalender` and restart Home Assistant. Keep the original ICS files if you need them later.

## Behavior and troubleshooting

- **Abfallkalender is missing from Add integration.** Check that `custom_components/abfallkalender/manifest.json` exists under the Home Assistant configuration directory, restart Home Assistant, and look at the Home Assistant logs if the issue persists.
- **The dashboard card is missing or fails to load.** Check for the resource `/abfallkalender/abfallkalender-card.js` as a **JavaScript module**, then reload the browser. On an existing card, check that it uses **Next collection overall** for the right calendar.
- **The ✅ is missing after an update.** Reload the dashboard. The registered module URL then loads the current card version. In `custom:abfallkalender-card`, tap the bin graphic or the bin name if there is no graphic.
- **A sensor shows `unknown` when you expect `off`.** The integration only reports `off` when it can confirm there is no collection on that day. It needs a later known date in the same calendar year. If the next known date is in the following year, the overall collection state also remains `unknown`. Check the imported annual file and the `hinweis` attribute.
- **A sensor shows `unavailable`.** The integration could not reliably load the data, an update failed, or the snapshot is stale. Check the integration status and the Home Assistant logs. Omit private calendar details from anything you share.
- **The file is invalid or unsupported.** The preview checks the ICS data. The file size limit is 2 MiB. Timed recurrence exceptions and `RANGE=THISANDFUTURE` are among the unsupported cases. [Recurring events and limits](../entwicklung/dokumentation/recurring-events.en.md)
- **Adding a file causes a conflict.** The integration rejects conflicting definitions of the same UID and keeps the existing file. To update an annual file already in the calendar, use **Replace an ICS file**.
- **An event title is missing.** The integration creates sensors for titles found in the current 730-day window. Check the file and its date range.
- **Dates have not updated.** The integration recalculates after each import and at local midnight. Check the configured time zone and entity IDs. Import an updated file if your provider changed the dates.

ICS files are stored locally in the Home Assistant configuration directory and can contain addresses or other personal data. Anonymize any examples before sharing them.
