# Instructions for coding agents

Read [architecture](docs/architecture.md), then follow [CONTRIBUTING.md](CONTRIBUTING.md). It
applies to agents and people alike, and CI enforces its ruff rules on every pull request.

Before you commit:

```sh
uv run ruff check --fix .
uv run ruff format .
uv run pytest -q
```

- Graphic assets (SVGs, drawings) live in the `ictdesign` library; the kit does interaction and
  keeps state.
- HTMX first, with the minimum plain JavaScript; open an issue before anything more complex.
- The kit never imports from a site and holds no course logic.
- Add tests and a changelog fragment in `changelog.d/` with every change; never edit
  `CHANGELOG.md` itself ([changelog.d/README.md](changelog.d/README.md)).
- Every code example in the docs must run as written, with exact output; `tests/test_docs.py`
  runs them all.
- Use American spelling in code, templates and docs (*fiber*, *meter*, *color*).
- Don't silence a ruff finding without a reason: `# noqa: CODE (why)`.
- Never put private claude.ai links (sessions, projects, threads, artifacts) in commits, pull
  requests, issues, comments or repo files: they open only for the owner and leak IDs. Leave
  out the `Claude-Session:` trailer and the session footer, write *Requested by* without a
  link, and describe a private document in words instead of linking it.
