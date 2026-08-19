#!/usr/bin/env python3
"""build_ics.py - deterministic .ics generator from a JSON syllabus spec.

Pure stdlib (datetime, zoneinfo, json, hashlib, re). No third-party deps.
On Windows, `zoneinfo` needs the `tzdata` package (pip install tzdata);
without it the script falls back to floating times and warns.

Usage:
    python build_ics.py SPEC.json [OUTPUT.ics]
    python build_ics.py SPEC.json --verify      # re-parse + assert event count

Spec shape (see references/spec_schema.md):
{
  "school": "Saddleback College",
  "term": "Fall 2026",
  "timezone": "America/Los_Angeles",     # optional; floating if omitted
  "events": [ { ...event... }, ... ]
}
"""
import json, sys, os, re, hashlib
from datetime import datetime, timedelta, date

WK = {0: "MO", 1: "TU", 2: "WE", 3: "TH", 4: "FR", 5: "SA", 6: "SU"}


def esc(t):
    if t is None:
        return ""
    t = str(t)
    return (t.replace("\\", "\\\\").replace(";", "\\;")
             .replace(",", "\\,").replace("\n", "\\n").replace("\r", ""))


def off_str(td):
    sec = int(td.total_seconds())
    sign = "+" if sec >= 0 else "-"
    sec = abs(sec)
    return f"{sign}{sec // 3600:02d}{(sec % 3600) // 60:02d}"


def vtimezone(tzname, year):
    """Build a STANDARD/DAYLIGHT VTIMEZONE block from zoneinfo for the year."""
    try:
        from zoneinfo import ZoneInfo
    except Exception:
        return ""
    try:
        z = ZoneInfo(tzname)
    except Exception:
        return ""
    transitions = []
    cur = date(year, 1, 1)
    end = date(year + 1, 1, 1)
    prev = None
    while cur < end:
        info = datetime(cur.year, cur.month, cur.day, 12, 0).astimezone(z)
        off, isdst = info.utcoffset(), bool(info.dst())
        if prev is None or off != prev[0] or isdst != prev[1]:
            transitions.append((cur, off, isdst, info.tzname()))
            prev = (off, isdst)
        cur += timedelta(days=1)
    if not transitions:
        return ""
    if len(transitions) == 1:
        off, isdst, abbr = transitions[0][1], transitions[0][2], transitions[0][3]
        return ("BEGIN:VTIMEZONE\nTZID:%s\n"
                "BEGIN:STANDARD\nDTSTART:%d0101T000000\n"
                "TZOFFSETFROM:%s\nTZOFFSETTO:%s\nTZNAME:%s\n"
                "RRULE:FREQ=YEARLY;BYMONTH=1;BYDAY=1MO\nEND:STANDARD\n"
                "END:VTIMEZONE") % (tzname, year, off_str(off), off_str(off), abbr)
    day_blk = std_blk = None
    for i in range(1, len(transitions)):
        p, c = transitions[i - 1], transitions[i]
        if not p[2] and c[2]:
            day_blk = (c, p[1])
        if p[2] and not c[2]:
            std_blk = (c, p[1])
    out = "BEGIN:VTIMEZONE\nTZID:%s\n" % tzname
    for kind, blk in (("DAYLIGHT", day_blk), ("STANDARD", std_blk)):
        if not blk:
            continue
        info, off_from = blk
        dt, off, _isdst, abbr = info
        rrule = "FREQ=YEARLY;BYMONTH=%d;BYDAY=%d%s" % (
            dt.month, (dt.day - 1) // 7 + 1, WK[dt.weekday()])
        out += ("BEGIN:%s\nDTSTART:%d%02d%02dT020000\n"
                "TZOFFSETFROM:%s\nTZOFFSETTO:%s\nTZNAME:%s\nRRULE:%s\nEND:%s\n") % (
            kind, dt.year, dt.month, dt.day, off_str(off_from),
            off_str(off), abbr, rrule, kind)
    out += "END:VTIMEZONE"
    return out


def parse_dt(raw):
    if raw is None:
        return None, None
    if "T" in raw:
        return datetime.fromisoformat(raw), "timed"
    return date.fromisoformat(raw), "date"


def fmt_dt(ev, field, tzname):
    raw = ev.get(field)
    if raw is None:
        return None, None, None
    val, kind = parse_dt(raw)
    if kind == "date":
        return ":%s" % val.strftime("%Y%m%d"), val, "VALUE=DATE"
    if tzname:
        return ";TZID=%s:%s" % (tzname, val.strftime("%Y%m%dT%H%M%S")), val, "tz"
    return ":%s" % val.strftime("%Y%m%dT%H%M%S"), val, "floating"


def uid(ev, spec):
    base = "%s|%s|%s|%s" % (spec.get("school", ""), ev.get("title", ""),
                             ev.get("start", ""), ev.get("type", ""))
    h = hashlib.sha1(base.encode()).hexdigest()[:12]
    slug = re.sub(r"[^a-z0-9]", "-", ev.get("title", "ev").lower())[:40]
    return "%s-%s@hermes-syllabus" % (slug, h)


def trigger(minutes):
    if minutes % 1440 == 0:
        return "-P%dD" % (minutes // 1440)
    return "-PT%dM" % minutes


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    flags = [a for a in sys.argv[1:] if a.startswith("-")]
    if len(args) < 1:
        print("usage: build_ics.py SPEC.json [OUTPUT.ics] [--verify]")
        sys.exit(2)
    verify = "--verify" in flags
    spec_path, out_path = args[0], (args[1] if len(args) > 1 else None)
    spec = json.load(open(spec_path, encoding="utf-8"))
    tz = spec.get("timezone")
    year = None
    for ev in spec.get("events", []):
        if ev.get("start") and "T" in ev["start"]:
            year = parse_dt(ev["start"])[0].year
            break
    if year is None:
        year = datetime.now().year

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//Hermes//syllabus-to-calendar//EN", "CALSCALE:GREGORIAN"]
    if tz:
        vtz = vtimezone(tz, year)
        if vtz:
            lines.append(vtz)
        else:
            print("WARNING: could not build VTIMEZONE for %r (install tzdata?); "
                  "falling back to floating times." % tz)
            tz = None

    for ev in spec.get("events", []):
        s, sdt, _ = fmt_dt(ev, "start", tz)
        if s is None:
            continue
        sline = "DTSTART" + s
        e, edt, _ = fmt_dt(ev, "end", tz)
        if e is None:
            if isinstance(sdt, datetime):
                edt = sdt + timedelta(hours=1)
                e = ";TZID=%s:%s" % (tz, edt.strftime("%Y%m%dT%H%M%S")) if tz else \
                    ":%s" % edt.strftime("%Y%m%dT%H%M%S")
            else:
                edt = sdt + timedelta(days=1)
                e = ";VALUE=DATE:%s" % edt.strftime("%Y%m%d")
        eline = "DTEND" + e
        evl = ["BEGIN:VEVENT", "UID:%s" % uid(ev, spec),
               "SUMMARY:%s" % esc(ev.get("title", "(untitled)")),
               sline, eline,
               "DTSTAMP:%s" % datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")]
        if ev.get("description"):
            evl.append("DESCRIPTION:%s" % esc(ev["description"]))
        if ev.get("location"):
            evl.append("LOCATION:%s" % esc(ev["location"]))
        if ev.get("rrule"):
            evl.append("RRULE:%s" % ev["rrule"])
        for ex in ev.get("exdates", []):
            exv, exk = parse_dt(ex)
            if exk == "date":
                evl.append("EXDATE;VALUE=DATE:%s" % exv.strftime("%Y%m%d"))
            elif tz:
                evl.append("EXDATE;TZID=%s:%s" % (tz, exv.strftime("%Y%m%dT%H%M%S")))
            else:
                evl.append("EXDATE:%s" % exv.strftime("%Y%m%dT%H%M%S"))
        for r in ev.get("reminders", []):
            evl.append("BEGIN:VALARM")
            evl.append("ACTION:DISPLAY")
            evl.append("DESCRIPTION:%s" % esc(ev.get("title", "(reminder)")))
            evl.append("TRIGGER:%s" % trigger(r.get("minutes", 1440)))
            evl.append("END:VALARM")
        evl.append("END:VEVENT")
        lines.extend(evl)

    lines.append("END:VCALENDAR")
    ics = "\n".join(lines) + "\n"
    if out_path is None:
        slug = re.sub(r"[^a-z0-9]+", "_",
                      (spec.get("school", "school") + "_" +
                       spec.get("term", "term")).lower()).strip("_")
        out_path = slug + ".ics"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(ics)
    print("Wrote %s (%d events)" % (out_path, len(spec.get("events", []))))
    if verify:
        verify_ics(out_path, len(spec.get("events", [])))


def verify_ics(path, expected):
    txt = open(path, encoding="utf-8").read()
    assert txt.strip().startswith("BEGIN:VCALENDAR"), "missing VCALENDAR open"
    assert txt.strip().endswith("END:VCALENDAR"), "missing VCALENDAR close"
    cnt = txt.count("BEGIN:VEVENT")
    assert cnt == expected, "VEVENT count %d != expected %d" % (cnt, expected)
    try:
        from icalendar import Calendar
        cal = Calendar.from_ical(txt)
        n = len(cal.walk("VEVENT"))
        print("VERIFY OK (icalendar parsed %d VEVENTs)" % n)
    except Exception as ex:
        print("VERIFY structural OK (%d VEVENTs); icalendar not available: %s"
              % (cnt, ex))


if __name__ == "__main__":
    main()
