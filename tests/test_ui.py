from importlib import metadata

from django.apps import apps
from django.contrib.staticfiles import finders
from django.template import Context, Template

from ictdesignappkit.ui.middleware import PermissionsPolicyMiddleware


def test_both_apps_install_without_models():
    for label in ("appkit_ui", "appkit_accounts"):
        assert list(apps.get_app_config(label).get_models()) == []


def test_base_layout_renders_with_its_blocks(client):
    response = client.get("/")
    html = response.content.decode()
    assert response.status_code == 200
    assert '<nav class="site-nav" aria-label="Site">' in html
    assert "/static/ictdesignappkit/css/appkit.css" in html
    assert f"Built on ictdesign {metadata.version('ictdesign')}" in html


def test_a_site_fills_the_blocks():
    page = Template(
        '{% extends "ictdesignappkit/base.html" %}'
        "{% block site_name %}<a class=brand href=/>ICT Design Tools</a>{% endblock %}"
        "{% block content %}<p>Hello</p>{% endblock %}"
    ).render(Context())
    assert "<a class=brand href=/>ICT Design Tools</a>" in page
    assert "<main><p>Hello</p></main>" in page


def test_static_files_ship_in_the_package():
    assert finders.find("ictdesignappkit/css/appkit.css")


def test_version_tags():
    html = Template("{% load appkit %}{% appkit_version %} {% library_version %}").render(Context())
    assert html == f"{metadata.version('ictdesignappkit')} {metadata.version('ictdesign')}"


def test_permissions_policy_is_set(client):
    response = client.get("/")
    assert response.headers["Permissions-Policy"] == PermissionsPolicyMiddleware.POLICY


def test_a_view_can_send_its_own_permissions_policy(client):
    response = client.get("/own-policy/")
    assert response.headers["Permissions-Policy"] == "camera=(self)"
