# Spec schema — `<school>_<term>.json`

The editable source-of-truth consumed by `scripts/build_ics.py`. Edit this (not
the `.ics`) when something changes mid-semester, then re-run the generator.

```json
{
  "school": "Saddleback College",     // string, shown in PRODID/comments
  "term": "Fall 2026",                // string, used for output filename
  "timezone": "America/Los_Angeles",  // IANA tz; omit for floating times
  "events": [
    {
      "type": "class",                // class | due | exam | project | holiday
      "title": "ACCT 1A — Lecture",
      "start": "2026-08-23T18:00:00", // local naive datetime (timed)
                                      // OR "2026-11-03" (all-day date)
      "end": "2026-08-23T20:50:00",   // optional; timed defaults +1h, all-day +1d
      "rrule": "FREQ=WEEKLY;BYDAY=MW;UNTIL=20261212T020000Z", // recurring only
      "exdates": ["2026-11-11", "2026-11-26"],  // holiday skips (date or datetime)
      "reminders": [                  // VALARMs; minutes before the event
        { "minutes": 4320 },          //   3 days
        { "minutes": 1440 },          //   1 day
        { "minutes": 120 }            //   2 hours
      ],
      "location": "BGS 203",
      "description": "Ch. 5-7 — bring notecard",
      "source": "ACCT 1A Syllabus p.2" // citation: where this came from
    }
  ]
}
```

## Field notes

- **`start`/`end`**: timed = `YYYY-MM-DDTHH:MM:SS`; all-day = `YYYY-MM-DD`.
- **`rrule`**: standard RFC-5545. `UNTIL` is UTC (`...Z`); the generator does not
  rewrite it, so author it in UTC.
- **`exdates`**: same date/datetime shape as `start`; skips a recurrence.
- **`reminders[].minutes`**: positive integer (0–40320). 3d=4320, 1d=1440, 2h=120.
- **`source`**: free text citation; keep it so every date is traceable.

## Minimal example

One all-day exam with a 1-day reminder:

```json
{
  "school": "Saddleback College",
  "term": "Fall 2026",
  "timezone": "America/Los_Angeles",
  "events": [
    {
      "type": "exam",
      "title": "ACCT 1A Exam 2",
      "start": "2026-11-03",
      "reminders": [{ "minutes": 1440 }],
      "source": "ACCT 1A Syllabus p.4"
    }
  ]
}
```
