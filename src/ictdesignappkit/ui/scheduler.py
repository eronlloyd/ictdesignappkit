"""The room scheduler's state and context: a day's bookings carried in the query, checked by the
library.

The browser keeps the bookings: each one is a ``b`` field in the scheduler's form, so every
request carries the whole day, the URL links to it and the server stores nothing. ``read``
turns a request's query into the day's bookings, applying an added or removed booking, and
``context`` gives the template everything to show: each booking with its field, the problems
``ictdesign.av.scheduling.check`` finds, the day's schedule with the free time, and the door
card. The library decides what is a problem and draws the door card; this module only reads
and writes the fields.

A booking's field is its local start and end, title, organizer and head count:
``09:00-10:00|Design review|Lee|8``.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Any
from urllib.parse import urlencode

from ictdesign.av.scheduling import (
    BookableRoom,
    Booking,
    SchedulingError,
    check,
    door_card,
    free,
    from_ical,
    schedule_table,
    to_ical,
)
from ictdesign.draw import to_svg

FIELD = "b"
ADD = ("start", "end", "title", "organizer", "people")


@dataclass(frozen=True, slots=True)
class Day:
    """A day's bookings as read from a request, and what could not be read."""

    bookings: tuple[Booking, ...]
    problems: tuple[dict, ...] = field(default=())


def _time(text: str) -> time:
    try:
        return time.fromisoformat(text.strip())
    except ValueError:
        raise SchedulingError(f"Give a time as HH:MM, not “{text.strip()}”.") from None


def _at(room: BookableRoom, day: date, text: str) -> datetime:
    return datetime.combine(day, _time(text), tzinfo=room.zone)


def booking(
    room: BookableRoom,
    day: date,
    start: str,
    end: str,
    title: str = "",
    organizer: str = "",
    people: str | int = "",
) -> Booking:
    """A booking of ``room`` on ``day`` from a form's text: local times as HH:MM, the head count
    as a whole number or blank."""
    text = str(people).strip()
    if text and not text.isdigit():
        raise SchedulingError(f"Give the number of people as a whole number, not “{text}”.")
    return Booking(
        room.room_id,
        _at(room, day, start),
        _at(room, day, end),
        title.strip(),
        organizer.strip(),
        int(text or 0),
    )


def encode(room: BookableRoom, b: Booking) -> str:
    """A booking as its form field, in the room's local time."""
    s, e = b.start.astimezone(room.zone), b.end.astimezone(room.zone)
    people = str(b.attendees or "")
    parts = (f"{s:%H:%M}-{e:%H:%M}", b.title, b.organizer, people)
    return "|".join(p.replace("|", "/") for p in parts)


def decode(room: BookableRoom, day: date, value: str) -> Booking:
    """A booking from its form field; raises ``SchedulingError`` when it can't be read."""
    times, *rest = value.split("|")
    start, sep, end = times.partition("-")
    if not sep:
        raise SchedulingError(f"Give a booking's times as HH:MM-HH:MM, not “{times}”.")
    title, organizer, people = (*rest, "", "", "")[:3]
    return booking(room, day, start, end, title, organizer, people)


def _problem(e: Exception, text: str) -> dict:
    return {"message": str(e), "severity": "error", "text": text, "span": [0, len(text)]}


def read(query: Mapping[str, Any], room: BookableRoom, day: date) -> Day:
    """The day's bookings from a request's query (a ``QueryDict`` or a dict of lists): every
    ``b`` field, less the one ``remove`` names (by its place, from 0), plus the one the
    ``add`` fields describe when ``add`` is sent. A field that can't be read becomes a problem
    in the editor's shape, and the rest still load."""

    def values(name: str) -> list[str]:
        if hasattr(query, "getlist"):
            return list(query.getlist(name))
        got = query.get(name, [])
        return [got] if isinstance(got, str) else list(got)

    def one(name: str) -> str:
        got = values(name)
        return got[-1] if got else ""

    fields = values(FIELD)
    remove = one("remove")
    if remove.isdigit() and int(remove) < len(fields):
        del fields[int(remove)]
    out: list[Booking] = []
    problems: list[dict] = []
    for value in fields:
        try:
            out.append(decode(room, day, value))
        except SchedulingError as e:
            problems.append(_problem(e, value))
    if "add" in query:
        try:
            out.append(booking(room, day, *(one(k) for k in ADD)))
        except SchedulingError as e:
            problems.append({"message": str(e), "severity": "error"})
    return Day(tuple(sorted(out, key=lambda b: b.start)), tuple(problems))


def read_ics(text: str, room: BookableRoom) -> Day:
    """The bookings of an iCalendar file for ``room``, read by the library; a file it can't
    read becomes one problem."""
    try:
        found = from_ical(text, room_id=room.room_id)
    except SchedulingError as e:
        return Day((), ({"message": str(e), "severity": "error"},))
    mine = (b for b in found if b.room_id == room.room_id)
    return Day(tuple(sorted(mine, key=lambda b: b.start)))


def ics(room: BookableRoom, bookings: Iterable[Booking], *, stamp: datetime) -> str:
    """The bookings as an iCalendar file, written by the library."""
    return to_ical(room, list(bookings), stamp=stamp)


def context(
    room: BookableRoom, day: Day | Iterable[Booking], on: date, *, now: datetime | None = None
) -> dict:
    """What ``ictdesignappkit/scheduler/day.html`` shows: the room, each booking with its field
    and place, the problems (what could not be read, then what the library's ``check``
    finds), the free time, the day's schedule as headings and rows (each marked free or
    not), the bookings as a query string (for an ``.ics`` link), and the door card at ``now``
    (None: no door card) as inline SVG."""
    if isinstance(day, Day):
        bookings, unread = list(day.bookings), list(day.problems)
    else:
        bookings, unread = list(day), []
    problems = unread + [
        {"message": p.message, "severity": p.severity} for p in check(room, bookings)
    ]
    table = schedule_table(room, bookings, on)
    local = room.zone
    gaps = {
        (f"{a.astimezone(local):%H:%M}", f"{b.astimezone(local):%H:%M}", "Free", "", "")
        for a, b in free(room, bookings, on)
    }
    return {
        "room": room,
        "day": on,
        "bookings": [
            {
                "booking": b,
                "field": encode(room, b),
                "index": i,
                "start": f"{b.start.astimezone(local):%H:%M}",
                "end": f"{b.end.astimezone(local):%H:%M}",
            }
            for i, b in enumerate(bookings)
        ],
        "problems": problems,
        "free": [(a.astimezone(local), b.astimezone(local)) for a, b in free(room, bookings, on)],
        "schedule": {
            "title": table.title,
            "headings": [c.label for c in table.columns],
            "rows": [{"cells": r, "free": r in gaps} for r in table.rows],
        },
        "query": urlencode([(FIELD, encode(room, b)) for b in bookings]),
        "now": f"{now.astimezone(local):%H:%M}" if now is not None else "",
        "door_card": to_svg(door_card(room, bookings, now)) if now is not None else "",
    }
