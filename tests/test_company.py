"""Signing in with a company's own accounts (``ictdesignappkit.accounts.company``). The provider
here is a stand-in that signs what it says, as a real one does."""

import json
import time
from urllib.parse import parse_qs, urlsplit

import pytest
import requests
from django.contrib.auth import get_user_model
from joserfc import jwt
from joserfc.jwk import RSAKey

from ictdesignappkit.accounts import company
from ictdesignappkit.accounts.models import Identity

User = get_user_model()
ISSUER = "https://id.example.com/acme"
PASSWORD = "a long enough password"  # noqa: S105 (tests only)
KEY = RSAKey.generate_key(2048, {"kid": "one"})
OTHER_KEY = RSAKey.generate_key(2048, {"kid": "one"})

pytestmark = pytest.mark.django_db


class Provider:
    """Answers the site as the provider would, and says ``claims`` of whoever signs in."""

    def __init__(self):
        self.claims = {"sub": "u-1", "email": "Lee@Example.com", "email_verified": True,
                       "given_name": "Lee", "family_name": "Ray"}  # fmt: skip
        self.key = KEY
        self.issuer = ISSUER
        self.down = False
        self.asked: dict[str, str] = {}
        self.posted: dict[str, str] = {}

    def answer(self, session, request, **kwargs):
        if self.down:
            raise requests.ConnectionError("no route")
        assert kwargs["timeout"] == company.TIMEOUT_S
        path = request.url.removeprefix(ISSUER)
        if path == "/.well-known/openid-configuration":
            said = {
                "issuer": self.issuer,
                "authorization_endpoint": f"{ISSUER}/authorize",
                "token_endpoint": f"{ISSUER}/token",
                "jwks_uri": f"{ISSUER}/keys",
                "id_token_signing_alg_values_supported": ["RS256", "none"],
            }
        elif path == "/keys":
            said = {"keys": [KEY.as_dict(private=False)]}
        else:
            assert path == "/token"
            self.posted = {k: v[0] for k, v in parse_qs(request.body).items()}
            now = int(time.time())
            claims = {"iss": ISSUER, "aud": "site", "iat": now, "exp": now + 300,
                      "nonce": self.asked["nonce"], **self.claims}  # fmt: skip
            token = jwt.encode({"alg": "RS256", "kid": "one"}, claims, self.key)
            said = {"access_token": "x", "token_type": "Bearer", "id_token": token}
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps(said).encode()
        response.headers["Content-Type"] = "application/json"
        response.request, response.url = request, request.url
        return response


@pytest.fixture
def provider(monkeypatch, settings):
    settings.ACCOUNTS_COMPANY = {
        "name": "Acme",
        "issuer": ISSUER,
        "client_id": "site",
        "client_secret": "hush",
    }
    company._client.cache_clear()
    made = Provider()
    monkeypatch.setattr(requests.Session, "send", lambda *a, **kw: made.answer(*a, **kw))
    return made


def come_in(client, provider, to=""):
    """Go to the provider and come back."""
    sent = client.get("/accounts/company/", {"next": to} if to else {})
    assert sent.status_code == 302, sent.content.decode()
    provider.asked = {k: v[0] for k, v in parse_qs(urlsplit(sent["Location"]).query).items()}
    return client.get("/accounts/company/done/", {"code": "c", "state": provider.asked["state"]})


def refused(page, words):
    said = page.content.decode()
    assert page.status_code == 403, said
    assert words in said
    assert "_auth_user_id" not in page.client.session


def test_a_site_without_a_provider_does_not_offer_one(client):
    assert "company" not in client.get("/accounts/login/").content.decode()
    assert client.get("/accounts/company/").status_code == 404
    assert client.get("/accounts/company/done/").status_code == 404


def test_someone_new_gets_an_account_and_keeps_it(client, provider):
    page = client.get("/accounts/login/", {"next": "/schedule/?a=1&b=2"}).content.decode()
    assert 'href="/accounts/company/?next=%2Fschedule%2F%3Fa%3D1%26b%3D2">Sign in with Acme' in page
    back = come_in(client, provider, "/schedule/?a=1&b=2")
    assert back["Location"] == "/schedule/?a=1&b=2"
    lee = User.objects.get()
    assert (lee.email, str(lee), lee.is_staff) == ("lee@example.com", "Lee Ray", False)
    assert not lee.has_usable_password()
    assert client.session["_auth_user_id"] == str(lee.pk)
    assert client.session.get_expiry_age() == 12 * 3600
    provider.claims = {"sub": "u-1", "email": "lee.ray@example.com"}  # the id is what counts
    client.logout()
    assert come_in(client, provider)["Location"] == "/"
    assert User.objects.get().email == "lee@example.com"


def test_the_provider_is_asked_as_the_standards_say(client, provider):
    come_in(client, provider)
    asked = provider.asked
    assert (asked["response_type"], asked["client_id"]) == ("code", "site")
    assert asked["redirect_uri"] == "http://testserver/accounts/company/done/"
    assert set(asked["scope"].split()) == {"openid", "email", "profile"}
    assert asked["code_challenge_method"] == "S256"
    assert len(provider.posted["code_verifier"]) >= 43


def test_an_account_that_is_there_is_linked_by_its_address(client, provider):
    lee = User.objects.create_user("lee@example.com", PASSWORD, first_name="L.")
    come_in(client, provider)
    assert Identity.objects.get().user == lee
    assert User.objects.get().first_name == "L."


@pytest.mark.parametrize("extra", [{"is_staff": True}, {"is_superuser": True}])
def test_an_administrators_account_is_never_linked(client, provider, extra):
    User.objects.create_user("lee@example.com", PASSWORD, **extra)
    refused(come_in(client, provider), "is an administrator here")
    assert not Identity.objects.exists()


def test_someone_who_becomes_an_administrator_signs_in_with_a_password_from_then_on(
    client, provider
):
    come_in(client, provider)
    client.logout()
    User.objects.update(is_staff=True)
    refused(come_in(client, provider), "is an administrator here")


def test_an_address_given_to_someone_else_does_not_open_the_old_account(client, provider):
    come_in(client, provider)
    client.logout()
    provider.claims["sub"] = "u-2"
    refused(come_in(client, provider), "belongs to someone else")


@pytest.mark.parametrize("verified", [None, False, "false", 1])
def test_an_address_the_provider_does_not_vouch_for_is_refused(client, provider, verified):
    provider.claims["email_verified"] = verified
    refused(come_in(client, provider), "did not say that Lee@Example.com is yours")
    assert not User.objects.exists()


def test_a_company_can_say_that_its_addresses_are_right(client, provider, settings):
    settings.ACCOUNTS_COMPANY["trust_email"] = True
    provider.claims = {"sub": "u-1", "preferred_username": "lee@example.com"}
    come_in(client, provider)
    assert User.objects.get().email == "lee@example.com"
    client.logout()
    provider.claims = {"sub": "u-2", "email": "kim@example.com", "email_verified": False}
    refused(come_in(client, provider), "is yours")


def test_no_address_is_refused(client, provider):
    provider.claims = {"sub": "u-1", "email_verified": True}
    refused(come_in(client, provider), "did not give your email address")


def test_a_site_can_leave_adding_people_to_its_administrators(client, provider, settings):
    settings.ACCOUNTS_COMPANY["add_people"] = False
    refused(come_in(client, provider), "There is no account for lee@example.com")
    User.objects.create_user("lee@example.com")
    assert come_in(client, provider).status_code == 302


def test_an_administrator_can_undo_a_link(client, provider):
    come_in(client, provider)
    lee, link = User.objects.get(), Identity.objects.get()
    client.force_login(User.objects.create_superuser("boss@example.com", PASSWORD))
    page = f"/admin/appkit_accounts/user/{lee.pk}/change/"
    assert "u-1" in client.get(page).content.decode()
    forms = {"TOTAL_FORMS": "1", "INITIAL_FORMS": "1", "0-id": link.pk, "0-user": lee.pk,
             "0-DELETE": "on"}  # fmt: skip
    client.post(page, {"email": lee.email, **{f"identities-{k}": v for k, v in forms.items()}})
    assert not Identity.objects.exists()


def test_someone_turned_off_stays_out(client, provider):
    come_in(client, provider)
    client.logout()
    User.objects.update(is_active=False)
    refused(come_in(client, provider), "turned off")


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "another-site"},
        {"iss": "https://elsewhere.example"},
        {"exp": int(time.time()) - 3600},
        {"nonce": "another"},
    ],
)
def test_a_statement_that_is_not_for_this_sign_in_is_refused(client, provider, claims):
    provider.claims |= claims
    refused(come_in(client, provider), "did not work")
    assert not User.objects.exists()


def test_a_forged_statement_is_refused(client, provider):
    provider.key = OTHER_KEY
    refused(come_in(client, provider), "did not work")


def test_coming_back_without_having_left_is_refused(client, provider):
    refused(client.get("/accounts/company/done/", {"code": "c", "state": "s"}), "did not work")
    assert come_in(client, provider).status_code == 302
    client.logout()
    again = {"code": "c", "state": provider.asked["state"]}
    refused(client.get("/accounts/company/done/", again), "did not work")


def test_what_the_provider_says_went_wrong_is_not_shown(client, provider):
    client.get("/accounts/company/")
    sent = {"error": "access_denied", "error_description": "call 555-0100"}
    page = client.get("/accounts/company/done/", sent)
    refused(page, "did not work")
    assert "555" not in page.content.decode()


def test_a_provider_that_is_down_or_is_another_one(client, provider):
    provider.down = True
    page = client.get("/accounts/company/")
    assert page.status_code == 502
    assert "be reached" in page.content.decode()
    provider.down, provider.issuer = False, "https://elsewhere.example"
    assert client.get("/accounts/company/").status_code == 502


@pytest.mark.parametrize(
    "to", ["https://elsewhere.example/", "//elsewhere.example", "javascript:x"]
)
def test_nobody_is_sent_to_another_site(client, provider, to):
    assert come_in(client, provider, to)["Location"] == "/"
