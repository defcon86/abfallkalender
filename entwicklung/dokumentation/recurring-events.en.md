# Recurring events

[Deutsch](wiederholungen.md) · **English**

These notes describe the recurrence prototype tested with Home Assistant 2026.11.3 on December 1, 2026. It embeds a snapshot of the experimental modules in `entwicklung/waste_collection_core/`. Changes to those modules require updating and testing the embedded copy. For the current integration's file management, see the [user guide](../../docs/user-guide.en.md).

## Supported events

The window parser handles individual events and the tested subset of `RRULE`, `RDATE`, and `EXDATE`. All-day series can include individual moved or canceled instances identified by their original `RECURRENCE-ID`. This includes instances moved into or out of the query window and instances already excluded with `EXDATE` in the series definition. For series with times, occurrences are calculated in UTC and the window boundaries follow local calendar days. Times without a time zone use the configured local time zone.

The prototype uses a rolling window of 730 calendar days and groups events by normalized title. It creates sensors as titles appear in that window. Existing sensors show `unknown` when the window was calculated successfully but contains no matching future event. They show `unavailable` if reading the calendar fails or the window is still based on the previous day.

## Limits

The parser rejects timed `RECURRENCE-ID` exceptions, `RANGE=THISANDFUTURE`, `EXRULE`, `RDATE` values of type `PERIOD`, and recurrence rules that exceed the supported frequency or use unsupported parameters. It also rejects nonexistent local times, unknown time zone identifiers, and orphaned or duplicate exceptions. Different definitions of the same UID across files count as a conflict even when the differences are limited to metadata. To update a file, use [Replace or remove a stored file](../../docs/user-guide.en.md#replace-or-remove-a-stored-file).

An experimental query across several files accepts up to 32 files, 128 series definitions, and 100 exceptions. Each series can contribute up to 1,000 evaluated events in a window no longer than five years, and the series cannot start more than 50 years before the window. Queries that exceed these limits report an error. For reference, a synthetic query with 100 exceptions to a daily series that began 30 years earlier took about 1.23 seconds on the development host.

## Tests and library comparison

The synthetic tests cover window boundaries, recurrences and exceptions, conflicts, timed series, and daylight saving time transitions. The example of an ambiguous autumn transition uses the first occurrence of that local time. A GUI test with three synthetic timed events passed. A live rollover at midnight and edits to individual timed occurrences were still open in this test record. Tests ran with `icalendar==7.3.2` locally and with `icalendar==6.3.1` and `python-dateutil==2.9.0.post0` in Home Assistant. For commands, see the [development guide in German](entwicklung.md).

A separate experiment used `ical==14.3.1`, the library available for Local Calendar in the test instance. Weekly `RRULE` and `EXDATE`, a moved occurrence, a canceled occurrence, and a daylight saving time transition worked in synthetic examples. Two cases in `entwicklung/experiments/recurrence/test_ical_ha.py` are expected failures. A series containing only `RDATE` omitted its initial `DTSTART` from the timeline, and `THISANDFUTURE` moved only one occurrence. Adding the missing `DTSTART` resolved that test case. The prototype uses its own window parser based on `icalendar` and `python-dateutil`.

[Home Assistant Local Calendar](https://www.home-assistant.io/integrations/local_calendar/) · [ical design and timeline](https://github.com/allenporter/ical/blob/main/DESIGN.md) · [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545)
