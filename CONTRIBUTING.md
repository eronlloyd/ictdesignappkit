# Contributing

Thank you for helping. The kit follows the coding standard of the
[`ictdesign` library](https://github.com/eronlloyd/ictdesign/blob/main/docs/contributing.md#coding-standard),
plus Django and security rules; ruff enforces the mechanical part, configured in
`pyproject.toml`, and CI runs it on every pull request.

Before you push:

```sh
uv run ruff check --fix .
uv run ruff format .
uv run pytest -q
```

- Read [architecture](docs/architecture.md) first: graphic assets belong in the library, and
  interaction and state in the apps.
- Add tests and a changelog line under *Unreleased* with every change.
- Every code example in the docs must run as a reader would paste it; `tests/test_docs.py` runs
  them all.
- Use American spelling (*fiber*, *meter*, *color*, *catalog*).
- Don't silence a ruff finding without a reason: `# noqa: CODE (why)`.
- While the version is 0.x, a renamed template block or CSS class bumps the minor version.

## Sign-off or contributor agreement

Not decided yet. Contributions will need either a DCO sign-off (`git commit -s`) or a
contributor license agreement; the choice is open in
[ictdesigntoolsweb#77](https://github.com/eronlloyd/ictdesigntoolsweb/issues/77). Until it is
settled, outside pull requests can be discussed but not merged.
