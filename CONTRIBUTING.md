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
- Add tests and a changelog fragment in [`changelog.d/`](changelog.d/README.md) with every
  change; never edit `CHANGELOG.md` itself.
- Every code example in the docs must run as a reader would paste it; `tests/test_docs.py` runs
  them all.
- Use American spelling (*fiber*, *meter*, *color*, *catalog*).
- Don't silence a ruff finding without a reason: `# noqa: CODE (why)`.
- While the version is 0.x, a renamed template block or CSS class bumps the minor version.

## Branches, merging and releases

The kit works the way the library does
([branches and merging](https://github.com/eronlloyd/ictdesign/blob/main/docs/contributing.md#branches-and-merging)):

- `main` is the trunk; a milestone that changes templates or the API may get a `release/x.y`
  branch, which takes that milestone's pull requests and merges into `main` once.
- Work reaches its base through a pull request from a short-lived branch, one open pull
  request per branch. Eron merges; feature pull requests are squash merged, branch-to-branch
  merges use a merge commit.
- A change that needs the library lands in `ictdesign` first; the kit's pull request then pins
  the new version and says so.
- Never put private claude.ai links (sessions, projects, chats, artifacts) or session trailers
  in files, commits, pull requests or issues; the *Hygiene* workflow checks pull requests.
- A release: `python scripts/changelog.py build X.Y.Z --date YYYY-MM-DD`, bump the version,
  merge, then tag `vX.Y.Z` on the merge commit once Eron says to; Eron approves the PyPI
  upload.

## Sign-off or contributor agreement

Not decided yet. Contributions will need either a DCO sign-off (`git commit -s`) or a
contributor license agreement; the choice is open in
[ictdesigntoolsweb#77](https://github.com/eronlloyd/ictdesigntoolsweb/issues/77). Until it is
settled, outside pull requests can be discussed but not merged.
