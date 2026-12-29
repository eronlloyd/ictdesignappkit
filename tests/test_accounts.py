"""People who sign in (``ictdesignappkit.accounts``)."""

import re
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction

User = get_user_model()
PASSWORD = "a long enough password"  # noqa: S105 (tests only)

pytestmark = pytest.mark.django_db


@pytest.fixture
def sam():
    return User.objects.create_user("Sam@Example.com", PASSWORD, first_name="Sam")


def sign_in(client, email="sam@example.com", password=PASSWORD, **more):
    return client.post("/accounts/login/", {"username": email, "password": password, **more})


def test_the_migrations_match_the_model():
    call_command("makemigrations", "appkit_accounts", check=True, dry_run=True, stdout=StringIO())


def test_an_email_address_is_one_account_however_it_is_typed(sam):
    assert sam.email == "sam@example.com"
    assert User.objects.get_by_natural_key("SAM@example.COM") == sam
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("SAM@EXAMPLE.COM", PASSWORD)


def test_the_database_refuses_an_address_that_is_not_in_lower_case(sam):
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.filter(pk=sam.pk).update(email="Sam@example.com")


def test_a_person_needs_an_address():
    with pytest.raises(ValueError, match="email address"):
        User.objects.create_user("", PASSWORD)


def test_a_person_may_have_no_password(client):
    user = User.objects.create_user("lee@example.com")
    assert not user.has_usable_password()
    assert sign_in(client, "lee@example.com", "").status_code == 200  # the form again


def test_a_new_person_is_not_an_administrator(sam):
    assert not sam.is_staff
    assert not sam.is_superuser


def test_a_person_is_shown_by_name_or_else_by_address(sam):
    assert (str(sam), sam.get_short_name()) == ("Sam", "Sam")
    sam.last_name = "Reed"
    assert str(sam) == sam.get_full_name() == "Sam Reed"
    sam.first_name = sam.last_name = ""
    assert str(sam) == "sam@example.com"


def test_only_an_address_and_a_password_are_needed(sam):
    sam.full_clean()


@pytest.mark.parametrize(
    ("field", "good", "bad"),
    [("time_zone", "America/New_York", "New York"), ("units", "imperial", "feet")],
)
def test_preferences_take_only_known_values(sam, field, good, bad):
    setattr(sam, field, good)
    sam.full_clean()
    setattr(sam, field, bad)
    with pytest.raises(ValidationError):
        sam.full_clean()


def test_createsuperuser_asks_only_for_an_address(monkeypatch):
    monkeypatch.setenv("DJANGO_SUPERUSER_PASSWORD", PASSWORD)
    call_command("createsuperuser", email="Boss@Example.com", interactive=False, stdout=StringIO())
    boss = User.objects.get(email="boss@example.com")
    assert boss.is_staff
    assert boss.is_superuser
    assert boss.check_password(PASSWORD)
    with pytest.raises(ValueError, match="is_staff"):
        User.objects.create_superuser("x@example.com", PASSWORD, is_staff=False)


def test_signing_in_and_out(client, sam):
    page = client.get("/accounts/login/")
    assert "no-store" in page["Cache-Control"]
    assert sign_in(client, "SAM@example.com").headers["Location"] == "/"
    assert client.session["_auth_user_id"] == str(sam.pk)
    assert client.get("/accounts/logout/").status_code == 405  # a link can't sign anyone out
    client.post("/accounts/logout/")
    assert "_auth_user_id" not in client.session


def test_a_wrong_password_and_an_unknown_address_look_the_same(client, sam):
    for page in (sign_in(client, password=PASSWORD[1:]), sign_in(client, "who@example.com")):
        errors = list(page.context["form"].non_field_errors())
        assert errors == ["That email address and password don't match an account."]


def test_someone_turned_off_cannot_sign_in_and_is_signed_out(client, sam):
    sign_in(client)
    sam.is_active = False
    sam.save()
    assert "/accounts/login/" in client.get("/accounts/password/").headers["Location"]
    assert sign_in(client).status_code == 200


def test_signing_in_never_leads_to_another_site(client, sam):
    assert sign_in(client, next="https://evil.example/").headers["Location"] == "/"
    client.post("/accounts/logout/")
    assert sign_in(client, next="/schedule/").headers["Location"] == "/schedule/"


def test_changing_a_password_signs_out_everywhere_else(client, sam, django_user_model):
    from django.test import Client

    other = Client()
    sign_in(client)
    sign_in(other)
    new = {"new_password1": "another long password", "new_password2": "another long password"}
    done = client.post("/accounts/password/", {"old_password": PASSWORD, **new}, follow=True)
    assert "Password changed" in done.content.decode()
    assert client.get("/accounts/password/").status_code == 200
    assert other.get("/accounts/password/").status_code == 302


def test_a_form_from_another_site_is_refused(sam):
    from django.test import Client

    assert sign_in(Client(enforce_csrf_checks=True)).status_code == 403


def test_an_administrator_adds_and_changes_people(client, sam):
    boss = User.objects.create_superuser("boss@example.com", PASSWORD)
    client.force_login(boss)
    new = {"email": "Lee@Example.com", "first_name": "Lee", "usable_password": "true",
           "password1": PASSWORD, "password2": PASSWORD}  # fmt: skip
    client.post("/admin/appkit_accounts/user/add/", new)
    lee = User.objects.get(email="lee@example.com")
    assert lee.check_password(PASSWORD)
    page = f"/admin/appkit_accounts/user/{lee.pk}/change/"
    assert client.get(page).status_code == 200
    none = {"identities-TOTAL_FORMS": "0", "identities-INITIAL_FORMS": "0"}
    client.post(page, {"email": "lee@example.com", "last_name": "Kay", **none})  # not "active"
    lee.refresh_from_db()
    assert lee.get_full_name() == "Kay"
    assert not lee.is_active
    assert client.get("/admin/appkit_accounts/user/?q=lee").status_code == 200


def test_an_administrator_cannot_add_the_same_address_twice(client, sam):
    client.force_login(User.objects.create_superuser("boss@example.com", PASSWORD))
    again = {"email": "SAM@example.com", "usable_password": "true",
             "password1": PASSWORD, "password2": PASSWORD}  # fmt: skip
    assert client.post("/admin/appkit_accounts/user/add/", again).status_code == 200
    assert User.objects.count() == 2


def test_only_a_superuser_decides_who_is_an_administrator(client, sam):
    boss = User.objects.create_superuser("boss@example.com", PASSWORD)
    helper = User.objects.create_user("helper@example.com", PASSWORD, is_staff=True)
    helper.user_permissions.set(
        Permission.objects.filter(content_type__app_label=User._meta.app_label)
    )
    client.force_login(helper)
    none = {"identities-TOTAL_FORMS": "0", "identities-INITIAL_FORMS": "0"}
    asked = {"last_name": "Kay", "is_active": "on", "is_staff": "on", "is_superuser": "on", **none}
    for person in (sam, helper, boss):
        page = f"/admin/appkit_accounts/user/{person.pk}/"
        client.post(f"{page}change/", {"email": person.email, **asked})
        new = {"password1": f"{PASSWORD}!", "password2": f"{PASSWORD}!", "usable_password": "true"}
        client.post(f"{page}password/", new)
    for person in (helper, boss):
        client.post(f"/admin/appkit_accounts/user/{person.pk}/delete/", {"post": "yes"})
    people = {person.email: person for person in User.objects.all()}
    changed = people["sam@example.com"]
    assert (changed.last_name, changed.is_staff, changed.is_superuser) == ("Kay", False, False)
    assert changed.check_password(f"{PASSWORD}!")
    for person in (helper, boss):
        kept = people[person.email]
        assert (kept.last_name, kept.is_superuser) == ("", person is boss)
        assert kept.check_password(PASSWORD)


@pytest.fixture
def by_email(settings):
    settings.ACCOUNTS_PASSWORD_EMAIL = True
    cache.clear()


def ask(client, email):
    return client.post("/accounts/forgot/", {"email": email}, follow=True).content.decode()


def test_a_site_that_sends_no_email_offers_no_new_password(client):
    assert "Forgot" not in client.get("/accounts/login/").content.decode()
    for page in ("", "sent/", "done/", "a/b/"):
        assert client.get(f"/accounts/forgot/{page}").status_code == 404


def test_someone_chooses_a_new_password_by_email(client, sam, by_email):
    assert 'href="/accounts/forgot/"' in client.get("/accounts/login/").content.decode()
    assert "on its way" in ask(client, "SAM@example.com")
    (sent,) = mail.outbox
    assert (sent.to, sent.subject) == (["sam@example.com"], "Choose a new password for testserver")
    link = re.search(r"http://testserver(/accounts/forgot/\S+)", sent.body)[1]
    page = client.get(link, follow=True)
    new = {"new_password1": "another long password", "new_password2": "another long password"}
    done = client.post(page.request["PATH_INFO"], new, follow=True).content.decode()
    assert "Password changed" in done
    assert sign_in(client, password="another long password").status_code == 302  # noqa: S106 (tests only)
    assert "used already" in client.get(link, follow=True).content.decode()


def test_a_site_that_asks_everyone_to_sign_in_leaves_these_pages_open(client, by_email, settings):
    settings.MIDDLEWARE = [
        *settings.MIDDLEWARE,
        "django.contrib.auth.middleware.LoginRequiredMiddleware",
    ]
    for page in ("", "sent/", "done/", "a/b/"):
        assert client.get(f"/accounts/forgot/{page}").status_code == 200


def test_nobody_else_gets_a_link_and_the_page_does_not_say_so(client, sam, by_email):
    User.objects.create_user("boss@example.com", PASSWORD, is_staff=True)
    User.objects.create_user("root@example.com", PASSWORD, is_superuser=True)
    User.objects.create_user("gone@example.com", PASSWORD, is_active=False)
    User.objects.create_user("company@example.com")
    said = {ask(client, f"{who}@example.com") for who in ("boss", "root", "gone", "company", "no")}
    assert not mail.outbox
    assert said == {ask(client, "sam@example.com")}
    assert len(mail.outbox) == 1


def test_a_mailbox_cannot_be_filled(client, sam, by_email):
    for _ in range(3):
        ask(client, "sam@example.com")
    assert len(mail.outbox) == 1
