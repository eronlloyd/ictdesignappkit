A room scheduler: `ictdesignappkit/scheduler/day.html`, a room's day of bookings with a form
to add and remove them, the library's problems, the day's schedule with its free time, the
door card and an `.ics` link, and `ictdesignappkit.ui.scheduler`, which reads the bookings from
the query (they travel in the form, so the server stores nothing) and gives the template its
context. Styled by `css/scheduler.css`. The kit now needs ictdesign 0.6.0 (#17).
