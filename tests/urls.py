from django.http import HttpResponse
from django.shortcuts import render
from django.urls import path


def page(request):
    return render(request, "ictdesignappkit/base.html")


def own_policy(request):
    response = HttpResponse("ok")
    response.headers["Permissions-Policy"] = "camera=(self)"
    return response


urlpatterns = [path("", page), path("own-policy/", own_policy)]
