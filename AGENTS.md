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
- Add tests and a changelog line under *Unreleased* with every change.
- Every code example in the docs must run as written, with exact output; `tests/test_docs.py`
  runs them all.
- Use American spelling in code, templates and docs (*fiber*, *meter*, *color*).
- Don't silence a ruff finding without a reason: `# noqa: CODE (why)`.
