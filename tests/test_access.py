"""Who Cloudflare Access says sent a request (``ictdesignappkit.access``)."""

import asyncio
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from ictdesignappkit import access
from ictdesignappkit.access import CloudflareAccess

AUD, OTHER = "a" * 64, "b" * 64
ISSUER = "https://example.cloudflareaccess.com"
CLOUDFLARE, FORGER = (rsa.generate_private_key(65537, 2048) for _ in range(2))


class Keys:
    """Stands in for Cloudflare's page of keys, and counts how often it is asked."""

    def __init__(self, *kids):
        self.kids, self.asked = kids or ("k1",), []

    def __call__(self, url):
        self.asked.append(url)
        if self.kids == ("down",):
            raise OSError("no route")
        public = jwt.algorithms.RSAAlgorithm.to_jwk(CLOUDFLARE.public_key(), as_dict=True)
        keys = [{**public, "kid": k, "alg": "RS256"} for k in self.kids]
        return json.dumps({"keys": keys}).encode()


def signed(key=CLOUDFLARE, kid="k1", algorithm="RS256", **changes):
    now = int(time.time())
    claims = {"iss": ISSUER, "aud": [AUD], "iat": now, "exp": now + 60, "email": "Sam@Example.com"}
    claims = {k: v for k, v in (claims | changes).items() if v is not None}
    return jwt.encode(claims, key, algorithm=algorithm, headers={"kid": kid})


def scope(*tokens):
    return {"type": "http", "headers": [(b"cf-access-jwt-assertion", t.encode()) for t in tokens]}


def who(*tokens, keys=None):
    return asyncio.run(CloudflareAccess("example", AUD, get=keys or Keys())(scope(*tokens)))


def test_a_person_who_signed_in():
    keys = Keys()
    assert who(signed(), keys=keys) == "sam@example.com"
    assert keys.asked == [f"{ISSUER}/cdn-cgi/access/certs"]
    assert who(signed(aud=[OTHER, AUD])) == "sam@example.com"


@pytest.mark.parametrize(
    "token",
    [
        signed(FORGER),
        signed(kid="k9"),
        signed(aud=[OTHER]),
        signed(aud=None),
        signed(iss="https://other.cloudflareaccess.com"),
        signed(exp=1),
        signed(exp=None),
        signed(iat=None),
        signed(nbf=int(time.time()) + 600),
        signed(email=None, common_name="a-service.access"),
        signed(email=["sam@example.com"]),
        signed(email=" "),
        signed("a secret of at least 32 characters", algorithm="HS256"),
        signed(None, algorithm="none"),
        signed()[:-6] + "AAAAAA",
        "junk",
        "a.b.c",
        "",
        "é",
    ],
)
def test_nobody_it_can_be_sure_of(token):
    assert who(token) is None


def test_no_header_or_two_of_them():
    assert who() is None
    assert who(signed(), signed()) is None
    plain = {
        "type": "http",
        "headers": [(b"cf-access-authenticated-user-email", b"sam@example.com")],
    }
    assert asyncio.run(CloudflareAccess("example", AUD, get=Keys())(plain)) is None


def test_keys_are_kept_and_asked_for_again_when_they_change(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(access.time, "monotonic", lambda: now[0])
    keys = Keys()

    async def go():
        check = CloudflareAccess("example", AUD, get=keys)
        for _ in range(3):
            assert await check(scope(signed()))
        assert len(keys.asked) == 1
        # Made-up keys don't make it ask over and over.
        for n in range(5):
            assert await check(scope(signed(kid=f"x{n}"))) is None
        assert len(keys.asked) == 1
        keys.kids, now[0] = ("k1", "k2"), now[0] + access.AGAIN_S + 1
        assert await check(scope(signed(kid="k2")))
        assert len(keys.asked) == 2
        # A key Cloudflare took away stops working within the hour, and an outage changes nothing.
        keys.kids, now[0] = ("down",), now[0] + access.KEEP_S + 1
        assert await check(scope(signed(kid="k2")))
        keys.kids, now[0] = ("k3",), now[0] + access.KEEP_S + 1
        assert await check(scope(signed(kid="k2"))) is None

    asyncio.run(go())


@pytest.mark.parametrize("answer", [b"", b"[]", b"{}", b'{"keys": [1]}', b'{"keys": []}'])
def test_a_page_of_keys_that_can_not_be_read_lets_nobody_in(answer):
    assert who(signed(), keys=lambda _: answer) is None


@pytest.mark.parametrize(
    ("team", "audience"),
    [
        ("example.cloudflareaccess.com", AUD),
        ("https://example", AUD),
        ("", AUD),
        ("example", ""),
        ("example", "A" * 64),
    ],
)
def test_settings_that_can_not_be_right(team, audience):
    with pytest.raises(ValueError, match="Give the"):
        CloudflareAccess(team, audience)
