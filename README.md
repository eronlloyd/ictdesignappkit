# ictdesignappkit

Shared Django apps for the ICT Design sites: the base layout, templates, static files, template
tags and security middleware that the [tools site](https://github.com/eronlloyd/ictdesigntools)
and the training site both install, built on the
[`ictdesign`](https://github.com/eronlloyd/ictdesign) library.

It holds these apps, and a site installs the ones it needs:

| App | Holds |
| --- | --- |
| `ictdesignappkit.ui` | Base layout, templates, static files, template tags, middleware. No models |
| `ictdesignappkit.canvas` | Drag from a palette onto a drawing, with a warning that asks for a reason: an alpha. No models: see [canvas](docs/canvas.md) |
| `ictdesignappkit.accounts` | People who sign in with their email address, and the pages for it. Needs a database: see [accounts](docs/accounts.md) |
| `ictdesignappkit.commands` | Web forms for the commands of `ictutils`, for an app that runs them: see [commands](docs/commands.md) |

Interactive UI is HTMX-first: server-rendered HTML that HTMX updates, plus the minimum plain
JavaScript where a gesture needs it. Drawings come from the library; the kit and the sites add
interaction and keep state. See [architecture](docs/architecture.md), the
[live text editor](docs/live-text.md) that the text-first tools share, the
[room scheduler](docs/scheduler.md), the
[player](docs/player.md) for animated drawings and [sign-in with Cloudflare Access](docs/access.md).

Status: an early skeleton (0.1.0.dev0). The shared parts move here from the tools site in small
pull requests, tracked in [ictdesigntools#79](https://github.com/eronlloyd/ictdesigntools/issues/79).

## Install

The kit needs Python 3.14 or later and Django 6.1.

```sh
uv add ictdesignappkit
```

Add the apps and the middleware to the site's settings:

```python
INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "ictdesignappkit.ui",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "ictdesignappkit.ui.middleware.PermissionsPolicyMiddleware",
]
```

A site where people sign in also installs `ictdesignappkit.accounts`: [accounts](docs/accounts.md) has its
settings.

Templates and static files live inside the package, so `APP_DIRS = True` and the staticfiles
app find them with no extra settings.

## Use the base layout

A site's pages extend `ictdesignappkit/base.html` and fill its blocks: `title`, `head`,
`site_name`, `nav`, `content`, `footer` and `scripts`. This renders a page outside a project,
to show the blocks at work:

```python
import django
from django.conf import settings

settings.configure(
    INSTALLED_APPS=["django.contrib.staticfiles", "ictdesignappkit.ui"],
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}],
    STATIC_URL="/static/",
)
django.setup()

from django.template import Context, Template

page = Template(
    '{% extends "ictdesignappkit/base.html" %}'
    "{% block title %}Conduit fill{% endblock %}"
    "{% block content %}<h1>Conduit fill</h1>{% endblock %}"
).render(Context())
print("<title>Conduit fill</title>" in page, "<main><h1>Conduit fill</h1></main>" in page)
```

```text
True True
```

## Develop

```sh
uv sync
uv run ruff check --fix .
uv run ruff format .
uv run pytest -q
```

To work on the kit and a site together, add
`ictdesignappkit = { path = "../ictdesignappkit", editable = true }` under `[tool.uv.sources]`
in the site's working copy. Never commit it: the site's `uv sync --locked` in CI catches a slip.

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [changelog](CHANGELOG.md).

## License

Apache-2.0: see [LICENSE](LICENSE).
