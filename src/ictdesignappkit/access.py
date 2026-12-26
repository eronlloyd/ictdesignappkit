"""Who sent a request to a site behind Cloudflare Access: the email address they signed in with.

Access asks each visitor to sign in before a request reaches the site, and adds a signed statement
of who they are. ``CloudflareAccess`` checks that statement and gives the address. A header alone
proves nothing, because anyone who reaches the server past Cloudflare can send one, so it is the
signature that counts, and that it was made for this application.

It needs the ``access`` extra: ``pip install "ictdesignappkit[access]"``.
"""

import asyncio
import json
import logging
import re
import time
from collections.abc import Callable
from urllib.request import Request, urlopen

import jwt

__all__ = ["CloudflareAccess"]

HEADER = b"cf-access-jwt-assertion"
KEEP_S = 3600  # how long Cloudflare's keys are used before they are asked for again
AGAIN_S = 60  # the least time between two asks, whatever visitors send
TIMEOUT_S = 5
LEEWAY_S = 30  # how far this clock and Cloudflare's may be apart
MAX_BYTES = 100_000

log = logging.getLogger(__name__)


def _get(url: str) -> bytes:
    # Cloudflare may turn away a request with the name Python gives by default.
    ask = Request(url, headers={"User-Agent": "ictdesignappkit"})  # noqa: S310 (always https)
    with urlopen(ask, timeout=TIMEOUT_S) as answer:  # noqa: S310 (always https)
        return answer.read(MAX_BYTES)


class CloudflareAccess:
    """Tells who sent a request from its ASGI scope, or None when nobody it can be sure of did:
    ``await access(scope)``.

    ``team`` is the name of the Zero Trust team, the ``example`` of
    ``example.cloudflareaccess.com``. ``audience`` is the Application Audience (AUD) tag of the
    Access application in front of this site: without it, a sign-in to any other application of
    the team would do here too. ``get`` fetches a URL, for a test to replace."""

    def __init__(self, team: str, audience: str, *, get: Callable[[str], bytes] = _get):
        if not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?", team):
            raise ValueError("Give the team's name only, such as example for "
                             "example.cloudflareaccess.com.")  # fmt: skip
        if not re.fullmatch(r"[0-9a-f]{64}", audience):
            raise ValueError("Give the application's AUD tag: 64 digits, 0 to 9 and a to f.")
        self.issuer, self.audience = f"https://{team}.cloudflareaccess.com", audience
        self._certs, self._get = f"{self.issuer}/cdn-cgi/access/certs", get
        self._keys: dict[str, jwt.PyJWK] = {}
        self._asked = float("-inf")
        self._lock = asyncio.Lock()

    async def __call__(self, scope: dict) -> str | None:
        """The email address the sender signed in with, in lower case."""
        tokens = [value for name, value in scope["headers"] if name.lower() == HEADER]
        if len(tokens) != 1:  # none, or someone added one of their own
            return None
        try:
            token = tokens[0].decode("ascii")
            key = await self._key(jwt.get_unverified_header(token).get("kid", ""))
            if key is None:
                return None
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
                leeway=LEEWAY_S,
                options={"require": ["exp", "iat", "aud", "iss"]},
            )
        except (jwt.PyJWTError, UnicodeDecodeError) as e:
            log.info("Refused a sign-in: %s", e)
            return None
        email = claims.get("email")  # a service token has none: it is not a person
        return email.strip().lower() or None if isinstance(email, str) else None

    async def _key(self, kid: str) -> jwt.PyJWK | None:
        """One of Cloudflare's keys. It changes them every few weeks, so an unknown one is a
        reason to ask again."""
        async with self._lock:
            since = time.monotonic() - self._asked
            if since > KEEP_S or (kid not in self._keys and since > AGAIN_S):
                self._asked = time.monotonic()
                try:
                    answer = await asyncio.to_thread(self._get, self._certs)
                    found = jwt.PyJWKSet.from_dict(json.loads(answer)).keys
                    self._keys = {k.key_id: k for k in found if k.key_id}
                except (OSError, ValueError, AttributeError, TypeError, jwt.PyJWTError) as e:
                    # The keys at hand stay good until Cloudflare can be asked again.
                    log.error("Can't get the keys of Cloudflare Access: %s", e)
            return self._keys.get(kid)
