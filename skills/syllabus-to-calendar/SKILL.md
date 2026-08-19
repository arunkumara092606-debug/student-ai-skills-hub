---
name: syllabus-to-calendar
description: Turn syllabi into importable .ics calendars with reminders.
version: 1.0.0
author: Artoria (Hermes Agent, Nous Research)
license: MIT
platforms: [windows, macos, linux]
metadata:
  hermes:
    tags: [calendar, syllabus, college, student, ics, planning, productivity]
    category: productivity
---

# Syllabus to Calendar

Turn one or more course syllabi into a single **`.ics` calendar file** any student
can import into Google Calendar, Apple Calendar, Outlook, or any RFC-5545 client —
plus an editable **`.json` source-of-truth** so changes mid-semester don't mean
re-extracting everything.

This is the calendar-agnostic, zero-auth public edition. It does NOT require the
student to grant OAuth or connect any account; the `.ics` just imports.

## When to Use

- "Build me a calendar from my syllabi / syllabus PDFs."
- "Put my class schedule and due dates on my calendar."
- "I dropped a course / the room changed — update my calendar."

Trigger on any syllabus-shaped input: `.pdf`, `.docx`, a portal/schedule
screenshot, an academic-calendar URL, or a mix. Works for one syllabus or several
at once.

## Procedure

1. **Inventory inputs.** Collect every syllabus file/URL the student provides.
   Detect duplicates or revised copies before parsing. Note the school, term,
   and timezone if stated (default `America/Los_Angeles` if unknown — ASK if
   ambiguous).
2. **Extract with citations.** For each syllabus, pull:
   - Recurring **class meetings** (day/time/room) → become `RRULE` events.
   - **Due dates**: assignments, essays, quizzes, exams, projects.
   - **Exam / project milestone** dates.
   - The school's **holiday / no-class** dates (for `EXDATE` skips).
   Every date must trace to a source location (page / section / portal field).
   Flag ambiguous dates rather than guessing (e.g. "11/26 listed but that's
   Thanksgiving break — confirm").
3. **Build the JSON spec.** Write a `<school>_<term>.json` matching
   `references/spec_schema.md`. Each event carries `type`, `title`, `start`,
   optional `end`/`rrule`/`exdates`/`reminders`/`location`/`description`/`source`.
   Recurring classes get an `rrule` (e.g. `FREQ=WEEKLY;BYDAY=MW;UNTIL=...`) and
   `exdates` for holidays. Due/exam events get `reminders` (e.g. 3 days / 1 day /
   2 hours before → `[{"minutes":4320},{"minutes":1440},{"minutes":120}]`).
4. **Generate the `.ics`.** Run the bundled generator (pure stdlib, no pip
   needed beyond optional `tzdata` on Windows):
   ```bash
   python scripts/build_ics.py <school>_<term>.json
   # also validates on write; add --verify to re-parse and assert event count
   python scripts/build_ics.py <school>_<term>.json --verify
   ```
   This emits `<school>_<term>.ics` with proper `VTIMEZONE`, `RRULE`, `EXDATE`,
   and `VALARM` blocks — the LLM does NOT hand-write iCalendar text.
5. **Deliver both files.** Hand the student the `.ics` (import it) and the `.json`
   (keep it — it's the editable source of truth). To change something later, edit
   the JSON and re-run step 4; no re-extraction needed.
6. **Optional anti-procrastination loop.** For students who want daily nudges,
   the editable JSON + a Hermes cron (`hermes cron create`) can re-run a
   CHECK-IN each evening from the due list. This is an opt-in extension, not part
   of the core `.ics` flow.

## Pitfalls

- **Timezones on Windows**: `zoneinfo` needs the `tzdata` package. If
  `build_ics.py` warns "tzdata missing", run `pip install tzdata`; without it the
  script falls back to floating times (valid but no DST handling).
- **All-day vs timed**: a due date with no time is all-day (`VALUE=DATE`); a
  class is timed. Don't silently invent a time for an all-day item.
- **Recurring classes + holidays**: a Monday lecture must `EXDATE` MLK Day etc.,
  or it shows on the holiday. Pull the school's academic calendar for the dates.
- **RRULE `UNTIL` is UTC**: the script handles conversion; do not hand-edit it.
- **Ambiguous syllabus dates**: a typo'd weekday (listed "Tue" but date is Fri)
  must be FLAGGED, not auto-"corrected." Surface it to the student.
- **Don't over-claim**: report the real event count from `--verify`, never a
  description of intent.

## Verification

- [ ] `build_ics.py ... --verify` prints `VERIFY OK` with the expected VEVENT count.
- [ ] Every due/exam event has a `VALARM` if reminders were requested.
- [ ] Recurring classes carry `RRULE` and `EXDATE` for each holiday.
- [ ] The `.ics` opens in a calendar app and imports without error.
- [ ] The `.json` source-of-truth is delivered alongside the `.ics`.
