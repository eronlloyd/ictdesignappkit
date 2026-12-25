from datetime import UTC, date, datetime

import pytest
from django.test import Client
from ictdesign.av.scheduling import BookableRoom, Booking, from_ical

from ictdesignappkit.ui import scheduler

ROOM = BookableRoom("2.104", "Conference 2.104", capacity=12)
DAY = date(2027, 1, 12)


def at(h, m=0):
    return datetime(2027, 1, 12, h, m, tzinfo=UTC)


def test_a_booking_round_trips_through_its_field():
    b = Booking("2.104", at(9), at(10), "Design review", "Lee", attendees=8)
    field = scheduler.encode(ROOM, b)
    assert field == "09:00-10:00|Design review|Lee|8"
    assert scheduler.decode(ROOM, DAY, field) == b


def test_fields_are_read_in_the_room_s_time_zone():
    room = BookableRoom("2.104", "Conference 2.104", capacity=12, timezone="America/New_York")
    b = scheduler.decode(room, DAY, "09:00-10:00|Stand-up||")
    assert b.start == datetime(2027, 1, 12, 14, tzinfo=UTC)
    assert scheduler.encode(room, b) == "09:00-10:00|Stand-up||"


def test_a_bar_in_a_title_cannot_split_the_field():
    b = Booking("2.104", at(9), at(10), "A|B", "Lee")
    assert scheduler.decode(ROOM, DAY, scheduler.encode(ROOM, b)).title == "A/B"


def test_reading_adds_and_removes():
    query = {
        "b": ["09:00-10:00|Design review|Lee|8", "11:00-12:00|Vendor call|Sam|6"],
        "remove": "0",
        "add": "1",
        "start": "14:00",
        "end": "15:30",
        "title": "Training",
        "organizer": "Ana",
        "people": "10",
    }
    day = scheduler.read(query, ROOM, DAY)
    assert [b.title for b in day.bookings] == ["Vendor call", "Training"]
    assert day.problems == ()


def test_a_field_that_cannot_be_read_is_a_problem_and_the_rest_still_load():
    day = scheduler.read({"b": ["9-10|Bad|x|1", "11:00-12:00|Vendor call|Sam|6"]}, ROOM, DAY)
    assert [b.title for b in day.bookings] == ["Vendor call"]
    [p] = day.problems
    assert p["message"] == "Give a time as HH:MM, not “9”."
    assert p["text"] == "9-10|Bad|x|1"


def test_a_bad_head_count_is_a_problem():
    query = {"add": "1", "start": "09:00", "end": "10:00", "people": "lots"}
    day = scheduler.read(query, ROOM, DAY)
    assert day.bookings == ()
    assert day.problems[0]["message"].startswith("Give the number of people")


def test_the_context_carries_the_library_s_problems_and_free_time():
    query = {"b": ["09:00-10:00|Design review|Lee|8", "10:00-11:00|Vendor call|Sam|14"]}
    c = scheduler.context(ROOM, scheduler.read(query, ROOM, DAY), DAY)
    assert len(c["problems"]) == 2
    assert "inside the 5 min buffer" in c["problems"][0]["message"]
    assert "brings 14 people to a room for 12" in c["problems"][1]["message"]
    assert [(a.strftime("%H:%M"), b.strftime("%H:%M")) for a, b in c["free"]] == [
        ("07:00", "08:55"),
        ("11:05", "19:00"),
    ]
    assert [r["free"] for r in c["schedule"]["rows"]] == [True, False, False, True]
    assert c["door_card"] == ""


def test_ics_comes_and_goes_through_the_library():
    day = scheduler.read({"b": ["09:00-10:00|Design review|Lee|8"]}, ROOM, DAY)
    text = scheduler.ics(ROOM, day.bookings, stamp=at(8))
    assert from_ical(text) == list(day.bookings)
    assert scheduler.read_ics(text, ROOM).bookings == day.bookings
    assert scheduler.read_ics("not a calendar", ROOM).bookings == ()


@pytest.fixture
def client(settings):
    settings.ROOT_URLCONF = "tests.urls"
    return Client()


def test_the_component_renders_every_booking_as_a_hidden_field(client):
    r = client.get("/schedule/", {"b": ["09:00-10:00|Design review|Lee|8"]})
    html = r.content.decode()
    assert r.status_code == 200
    assert '<input type="hidden" name="b" value="09:00-10:00|Design review|Lee|8">' in html
    assert 'hx-get="/schedule/"' in html
    assert 'name="remove" value="0"' in html
    assert "In use until 10:00" in html
    assert 'href="ics/?b=09%3A00-10%3A00%7CDesign+review%7CLee%7C8"' in html


def test_text_from_the_query_is_escaped_everywhere(client):
    r = client.get("/schedule/", {"b": ["09:00-10:00|<script>x</script>|Lee|8"]})
    html = r.content.decode()
    assert "<script>x</script>" not in html
    assert "&lt;script&gt;" in html


def test_the_ics_view_answers_the_same_fields(client):
    r = client.get("/schedule/ics/", {"b": ["09:00-10:00|Design review|Lee|8"]})
    assert r["Content-Type"] == "text/calendar"
    assert "SUMMARY:Design review" in r.content.decode()


def test_times_show_in_the_room_s_zone_whatever_the_site_s(client, settings):
    settings.TIME_ZONE = "America/Chicago"
    html = client.get("/schedule/", {"b": ["09:00-10:00|Design review|Lee|8"]}).content.decode()
    assert "<td>09:00</td><td>10:00</td>" in html
    assert "The door card at 09:20" in html
