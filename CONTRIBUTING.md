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

## Parallel work

Components are built at the same time, from people and from Claude threads, so each keeps to
its own files:

- **A component is its own module**, `ui/<component>.py`, with its templates in
  `templates/ictdesignappkit/<component>/`, its styles in its own stylesheet,
  `css/<component>.css` under `static/ictdesignappkit/` (not in `appkit.css`), and its tests
  in `tests/test_<component>.py`; `tests/test_components.py` checks the layout.
- **Shared files**: `templatetags/appkit.py`, `base.html`, `appkit.css` and `pyproject.toml`.
  Keep a component's edit to them to a line or two (one tag that calls into the component's
  module), and say in the pull request that it touches one.
- **Claim the issue** (assign it and add the `claimed` label) before starting, and don't start
  on an issue someone else has claimed.
- A change a site needs lands here first; the site pins the merge commit or the release.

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

## Contributor terms

The kit takes contributions on the library's terms
([contributor terms](https://github.com/eronlloyd/ictdesign/blob/main/docs/contributing.md#contributor-terms)):

- **Sign off every commit** under the [Developer Certificate of Origin](https://developercertificate.org/)
  with `git commit -s`. The *DCO* check fails a pull request from a fork whose commits lack
  the `Signed-off-by` line; `git rebase --signoff main` adds it to commits you already made.
- **License.** Code you contribute is licensed under the [Apache License 2.0](LICENSE). You
  keep the copyright in what you write; the project publishes as *ictdesign.dev*.
- **AI tools** are welcome on the library's terms
  ([AI-assisted contributions](https://github.com/eronlloyd/ictdesign/blob/main/docs/contributing.md#ai-assisted-contributions)): you
  sign off, say which tool helped, and can explain every line.

## Your first pull request

Work the way the library's guide describes
([your first pull request](https://github.com/eronlloyd/ictdesign/blob/main/docs/contributing.md#your-first-pull-request)): claim an
issue by commenting on it, fork, branch from `main`, run the commands above, sign off, and
open the pull request with *Allow edits by maintainers* ticked. A code owner
([`.github/CODEOWNERS`](.github/CODEOWNERS)) reviews it, and the library's
[review checklist](https://github.com/eronlloyd/ictdesign/blob/main/docs/contributing.md#reviewing) and response times apply. How the
project is run is in the library's [governance](https://github.com/eronlloyd/ictdesign/blob/main/GOVERNANCE.md).
