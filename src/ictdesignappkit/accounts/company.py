"""Signing in with a company's own accounts, over OpenID Connect (``docs/accounts.md``).

The site sends the person to the provider, which says who they are. Authlib checks that: the state,
the nonce, the signature, the issuer and that it was made for this site. This module decides which
account it is, by the provider's own id for the person. An email address is only used once, to find
or make the account, because addresses change and are given to someone else.
"""

import logging
from functools import lru_cache
from typing import Any
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import REDIRECT_FIELD_NAME, login
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import redirect, render, resolve_url
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import Identity, User

DEFAULTS = {"name": "your company", "trust_email": False, "add_people": True, "session_hours": 12}
NEXT = "accounts_company_next"  # in the session, while the person is at the provider
TIMEOUT_S = 10
log = logging.getLogger("ictdesignappkit.accounts")


class RefusedError(Exception):
    """Why someone can't come in, in words for them."""


def config() -> dict[str, Any] | None:
    """``settings.ACCOUNTS_COMPANY`` with its defaults, or None if the site has none."""
    given = getattr(settings, "ACCOUNTS_COMPANY", None)
    return DEFAULTS | given if given else None


def login_context(request, next_url: str) -> dict[str, str]:
    """What the sign-in page needs to offer it: nothing if the site has no provider."""
    if not (company := config()):
        return {}
    query = f"?{urlencode({REDIRECT_FIELD_NAME: next_url})}" if next_url else ""
    return {"company_name": company["name"], "company_url": reverse("accounts:company") + query}


@lru_cache(maxsize=4)
def _client(issuer: str, client_id: str, client_secret: str):
    """The provider, which keeps what it publishes about itself, its keys too."""
    from authlib.integrations.django_client import OAuth

    return OAuth().register(
        "company",
        client_id=client_id,
        client_secret=client_secret,
        issuer=issuer,
        server_metadata_url=f"{issuer.rstrip('/')}/.well-known/openid-configuration",
        client_kwargs={
            "scope": "openid email profile",
            "code_challenge_method": "S256",
            "default_timeout": TIMEOUT_S,
        },
    )


def _start(request, company: dict[str, Any]):
    provider = _client(company["issuer"], company["client_id"], company["client_secret"])
    return provider.authorize_redirect(
        request, request.build_absolute_uri(reverse("accounts:company_done"))
    )


def _claims(request, company: dict[str, Any]) -> dict[str, Any]:
    """What the provider says about the person, once all of it has been checked."""
    provider = _client(company["issuer"], company["client_id"], company["client_secret"])
    claims = provider.authorize_access_token(request).get("userinfo")
    if not claims:
        raise RefusedError(f"{company['name']} did not say who you are.")
    return claims


def _address(claims: dict[str, Any], company: dict[str, Any]) -> str:
    """The person's email address, if the provider vouches for it."""
    said = claims.get("email_verified")
    address = claims.get("email") or ""
    if company["trust_email"]:
        address = address or claims.get("preferred_username") or ""
        vouched = said is not False and said != "false"
    else:
        vouched = said is True or said == "true"  # some send text
    try:
        validate_email(address)
    except ValidationError:
        raise RefusedError(f"{company['name']} did not give your email address.") from None
    if not vouched:
        raise RefusedError(f"{company['name']} did not say that {address} is yours.")
    return address.lower()


@transaction.atomic
def person_for(claims: dict[str, Any], company: dict[str, Any]) -> User:
    """The account of the person the provider names, made or linked the first time."""
    who = {"issuer": company["issuer"], "subject": str(claims["sub"])}
    known = Identity.objects.select_related("user").filter(**who).first()
    if known:
        user = known.user
    else:
        address = _address(claims, company)
        user = User.objects.filter(email=address).first()
        if not user:
            if not company["add_people"]:
                raise RefusedError(f"There is no account for {address} here.")
            names = {
                field: str(claims.get(claim) or "")[:150]
                for field, claim in (("first_name", "given_name"), ("last_name", "family_name"))
            }
            user = User.objects.create_user(address, **names)
        elif user.identities.filter(issuer=company["issuer"]).exists():
            raise RefusedError(f"{address} belongs to someone else's account here.")
    # Whoever runs the provider could otherwise make themselves an administrator here. It is asked
    # each time, as someone may have become one since their account was linked.
    if user.is_staff or user.is_superuser:
        raise RefusedError(f"{user.email} is an administrator here, who signs in with a password.")
    if not user.is_active:
        raise RefusedError("Your account here is turned off.")
    if not known:
        Identity.objects.create(user=user, **who)
    return user


def _refuse(request, why: str, status: int = 403):
    template = "ictdesignappkit/accounts/refused.html"
    return render(request, template, {"why": why}, status=status)


@login_not_required
@never_cache
@require_GET
def start(request):
    """Send the person to the provider."""
    if not (company := config()):
        raise Http404
    from authlib.integrations.base_client import OAuthError
    from requests import RequestException

    request.session[NEXT] = request.GET.get(REDIRECT_FIELD_NAME, "")
    try:
        return _start(request, company)
    except (OAuthError, RequestException, ValueError) as error:
        log.warning("Signing in with the company's account failed: %r", error)
        return _refuse(request, f"{company['name']} can't be reached. Try again later.", 502)


@login_not_required
@never_cache
@require_GET
def done(request):
    """The person is back from the provider: sign them in."""
    if not (company := config()):
        raise Http404
    from authlib.integrations.base_client import OAuthError
    from requests import RequestException

    try:
        user = person_for(_claims(request, company), company)
    except RefusedError as refused:
        return _refuse(request, str(refused))
    except (OAuthError, RequestException, ValueError, IntegrityError) as error:
        # Such as someone who said no at the provider, a page opened twice, or a wrong secret.
        log.warning("Signing in with the company's account failed: %r", error)
        return _refuse(request, f"Signing in with {company['name']} did not work. Try again.")
    to = request.session.pop(NEXT, "")
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    # Someone taken off at the provider keeps their session here, so it can't be long.
    request.session.set_expiry(company["session_hours"] * 3600)
    safe = url_has_allowed_host_and_scheme(
        to, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    )
    return redirect(to if safe else resolve_url(settings.LOGIN_REDIRECT_URL))
