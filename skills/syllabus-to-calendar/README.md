# syllabus-to-calendar (Hermes skill)

Turn one or more course syllabi into a single **`.ics` calendar file** any
student can import into Google Calendar, Apple Calendar, Outlook, or any
RFC-5545 calendar app — plus an editable **`.json` source-of-truth** so
mid-semester changes don't mean re-extracting everything.

Zero auth, zero account connection. The `.ics` just imports.

## What it does

- Extracts class meetings, due dates, exams, projects, and holiday/no-class
  dates from syllabi (`.pdf`, `.docx`, portal screenshots, academic-calendar
  URLs).
- Emits `<school>_<term>.ics` with proper `VTIMEZONE`, recurring `RRULE`,
  holiday `EXDATE` skips, and configurable `VALARM` reminders.
- Keeps `<school>_<term>.json` as the editable spec — edit it and re-run to
  regenerate, no re-extraction.

## Install (Hermes)

```bash
hermes skills install <owner>/<repo>/syllabus-to-calendar
# or, once the tap is added:
hermes skills tap add <owner>/<repo>
hermes skills install <owner>/<repo>/syllabus-to-calendar
```

## Use

Drop your syllabi into chat and say "build me a calendar from these." The agent
follows the skill's Procedure, writes the JSON spec, then runs:

```bash
python scripts/build_ics.py <school>_<term>.json --verify
```

Import the resulting `.ics` into your calendar app.

## Requirements

- Python 3.9+ (uses stdlib `zoneinfo`).
- On **Windows**, `pip install tzdata` so timezone handling works. Without it
  the generator falls back to floating times (valid, but no DST correction).

## License

MIT
