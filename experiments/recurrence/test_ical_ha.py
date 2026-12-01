"""Probe recurrence behavior of HA 2026.11.3's existing ical dependency."""

from datetime import date, datetime
from unittest import TestCase, expectedFailure, main
from zoneinfo import ZoneInfo

from ical.calendar_stream import IcsCalendarStream

ZONE = ZoneInfo("Europe/Berlin")


def event(lines):
    return 'BEGIN:VEVENT\nUID:series\nDTSTAMP:20261201T000000Z\n' + lines + 'END:VEVENT\n'


def dates(*events):
    text = 'BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n' + ''.join(events) + 'END:VCALENDAR\n'
    calendar = IcsCalendarStream.calendar_from_ics(text)
    values = calendar.timeline_tz(ZONE).overlapping(datetime(2027, 1, 1, tzinfo=ZONE), datetime(2027, 2, 1, tzinfo=ZONE))
    return [(e.dtstart, e.status.value if e.status else '') for e in values if not e.status or e.status.value != 'CANCELLED']


class RecurrenceTests(TestCase):
    def test_rrule_and_exdate(self):
        events = dates(event('DTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY;COUNT=3\nEXDATE;VALUE=DATE:20270108\n'))
        self.assertEqual([x[0] for x in events], [date(2027, 1, 1), date(2027, 1, 15)])

    @expectedFailure
    def test_rdate(self):
        events = dates(event('DTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRDATE;VALUE=DATE:20270105,20270110\n'))
        self.assertEqual([x[0] for x in events], [date(2027, 1, 1), date(2027, 1, 5), date(2027, 1, 10)])

    def test_moved_instance(self):
        events = dates(event('DTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY;COUNT=3\n'), event('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270109\nSUMMARY:Bio\n'))
        self.assertEqual([x[0] for x in events], [date(2027, 1, 1), date(2027, 1, 9), date(2027, 1, 15)])

    def test_timed_recurrence_across_daylight_saving(self):
        text = ('BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//test//EN\n'
                + event('DTSTART;TZID=Europe/Berlin:20270321T113000\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY;COUNT=3\n')
                + 'END:VCALENDAR\n')
        calendar = IcsCalendarStream.calendar_from_ics(text)
        occurrences = calendar.timeline_tz(ZONE).overlapping(datetime(2027, 3, 20, tzinfo=ZONE), datetime(2027, 4, 10, tzinfo=ZONE))
        self.assertEqual([(e.dtstart.date(), e.dtstart.hour, e.dtstart.utcoffset().total_seconds()) for e in occurrences], [(date(2027, 3, 21), 11, 3600), (date(2027, 3, 28), 11, 7200), (date(2027, 4, 4), 11, 7200)])

    def test_cancelled_instance(self):
        events = dates(event('DTSTART;VALUE=DATE:20270101\nSUMMARY:Bio\nRRULE:FREQ=WEEKLY;COUNT=3\n'), event('RECURRENCE-ID;VALUE=DATE:20270108\nDTSTART;VALUE=DATE:20270108\nSTATUS:CANCELLED\nSUMMARY:Bio\n'))
        self.assertEqual([x[0] for x in events], [date(2027, 1, 1), date(2027, 1, 15)])


if __name__ == '__main__':
    main()
