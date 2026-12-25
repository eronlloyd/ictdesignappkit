# Room scheduler

A room's day of bookings that a site can put on a page: the bookings, a form to add one, the
problems the library finds, the day's schedule with its free time and the door card the
scheduling panel shows. The library ([`ictdesign.av.scheduling`](https://www.ictdesign.dev/reference/av/scheduling/))
holds the rooms, the frozen `Booking` values, the checks, iCalendar and the door card; the kit
reads and writes the form and keeps no state of its own.

## Where the bookings live

In the browser. Each booking is a hidden `b` field in the scheduler's form, so every request
carries the whole day, the address bar links to it, and the server stores nothing. Adding or
removing a booking is a GET like any other, which HTMX swaps into the page; without
JavaScript the buttons send the same GET. No JavaScript of the kit's own runs. A site that
wants the day kept between visits saves it its own way: the kit doesn't write to
`localStorage`.

A booking's field is its local start and end, title, organizer and head count:

```python
from datetime import UTC, date, datetime

from ictdesign.av.scheduling import BookableRoom, Booking

from ictdesignappkit.ui import scheduler

room = BookableRoom("2.104", "Conference 2.104", capacity=12)
b = Booking(
    "2.104",
    datetime(2027, 1, 12, 9, tzinfo=UTC),
    datetime(2027, 1, 12, 10, tzinfo=UTC),
    "Design review",
    "Lee",
    attendees=8,
)
print(scheduler.encode(room, b))
print(scheduler.decode(room, date(2027, 1, 12), "09:00-10:00|Design review|Lee|8") == b)
```

```text
09:00-10:00|Design review|Lee|8
True
```

## The view

`scheduler.read` turns a request's query into the day: every `b` field, less the one `remove`
names, plus the one the add form describes. `scheduler.context` gives the template what it
shows. A field that can't be read becomes a problem, shaped for the kit's problem list, and
the rest of the day still loads:

```python
from datetime import UTC, date, datetime

from ictdesign.av.scheduling import BookableRoom

from ictdesignappkit.ui import scheduler

room = BookableRoom("2.104", "Conference 2.104", capacity=12)
query = {
    "b": ["09:00-10:00|Design review|Lee|8", "9-10|Stand-up||"],
    "add": "1",
    "start": "10:00",
    "end": "11:00",
    "title": "Vendor call",
    "people": "14",
}
day = scheduler.read(query, room, date(2027, 1, 12))
c = scheduler.context(room, day, date(2027, 1, 12), now=datetime(2027, 1, 12, 9, 20, tzinfo=UTC))
for p in c["problems"]:
    print(p["message"])
print([row["cells"][2] for row in c["schedule"]["rows"]])
```

```text
Give a time as HH:MM, not “9”.
Conference 2.104: “Vendor call” starts 10:00, inside the 5 min buffer after “Design review” (ends 10:00).
Conference 2.104: “Vendor call” brings 14 people to a room for 12.
['Free', 'Design review', 'Vendor call', 'Free']
```

In a Django view, pass `request.GET` and render the template with the context, the URL the
form sends to and, if the site offers one, the URL of its `.ics` download:

```django
{% include "ictdesignappkit/scheduler/day.html" with action=request.path ics_action="ics/" %}
```

| Variable | Default | What it is |
| --- | --- | --- |
| `action` | | The URL the form GETs, usually the page's own |
| `target` | `scheduler` | The id of the component, which each response replaces |
| `ics_action` | none | A URL that answers the same `b` fields with an `.ics` file; none: no link |
| `fields` | none | A template of more inputs in the form, such as the day or the door card's time |
| `button_class` | none | Classes for the **Add** button |

The component carries `hx-select`, so the view may return the whole page or the component
alone.

## iCalendar

`scheduler.ics` writes the day as an iCalendar file and `scheduler.read_ics` reads one back,
both through the library; a file the library can't read becomes a problem.

## Styles

`ictdesignappkit/css/scheduler.css` lays out the tables, the add form and the door card. Link
it with `css/live.css`, which styles the problem list.
