from datetime import UTC, date, datetime

from django.contrib import admin
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import include, path
from ictdesign.av.scheduling import BookableRoom

from ictdesignappkit.ui import scheduler

ROOM = BookableRoom("2.104", "Conference 2.104", capacity=12)
DAY = date(2027, 1, 12)


def page(request):
    return render(request, "ictdesignappkit/base.html")


def own_policy(request):
    response = HttpResponse("ok")
    response.headers["Permissions-Policy"] = "camera=(self)"
    return response


def schedule(request):
    """A site's scheduler view: read the day from the query, give the template its context."""
    day = scheduler.read(request.GET, ROOM, DAY)
    now = datetime(2027, 1, 12, 9, 20, tzinfo=UTC)
    context = scheduler.context(ROOM, day, DAY, now=now)
    return render(
        request, "scheduler_page.html", {**context, "action": request.path, "ics_action": "ics/"}
    )


def schedule_ics(request):
    day = scheduler.read(request.GET, ROOM, DAY)
    stamp = datetime(2027, 1, 12, 8, tzinfo=UTC)
    return HttpResponse(
        scheduler.ics(ROOM, day.bookings, stamp=stamp), content_type="text/calendar"
    )


urlpatterns = [
    path("", page),
    path("accounts/", include("ictdesignappkit.accounts.urls")),
    path("admin/", admin.site.urls),
    path("own-policy/", own_policy),
    path("schedule/", schedule),
    path("schedule/ics/", schedule_ics),
]
