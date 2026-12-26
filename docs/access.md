# Sign-in with Cloudflare Access

A site can leave sign-in to [Cloudflare Access](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/):
Cloudflare asks each visitor who they are and lets in the ones your policy names. The site then
needs to know which of them sent a request. `ictdesignappkit.access` works that out.

Install the kit with its `access` extra, `ictdesignappkit[access]`, and give it two things from Zero
Trust:

- the **team name**, under *Settings*;
- the **AUD tag** of the Access application in front of the site, in the application's additional
  settings.

Neither is a secret. The check is a function of a request's ASGI scope, so it works in front of a
Django site as well as inside one:

```python
import asyncio

from ictdesignappkit.access import CloudflareAccess

who = CloudflareAccess("example", audience="0123456789abcdef" * 4)

request = {"type": "http", "headers": []}  # an ASGI scope: nobody has signed in here
print(asyncio.run(who(request)))
```

```text
None
```

Someone who has signed in gives their email address in lower case. Everything else gives `None`: no
statement from Access, one that is forged, out of date or made for another application, and a service
token, which is not a person. Refuse a request that gives `None`.

- **It checks the signature**, with the keys Cloudflare publishes for the team. Never go by the
  `Cf-Access-Authenticated-User-Email` header, which anyone who reaches the server directly can send.
- **Keys are kept for an hour.** If Cloudflare can't be reached, the last ones go on working. At the
  start there are none, so nobody gets in until it can be.
- **Who may come in is Cloudflare's to decide**, in the application's policy. Someone taken off the
  policy keeps access until their session ends, so revoke the session as well.
