# Changelog

Versions are tagged `v0.1.0`, `v0.2.0` and so on. While the version is 0.x, a renamed template
block or CSS class bumps the minor number.

## Unreleased

- `AGENTS.md` now tells agents never to put private claude.ai links in commits, pull
  requests, issues or repo files.
- Package skeleton: the `ictdesignappkit.ui` app (base layout with `title`, `head`,
  `site_name`, `nav`, `content`, `footer` and `scripts` blocks, a placeholder stylesheet, the
  `appkit_version` and `library_version` template tags, `PermissionsPolicyMiddleware`) and a
  minimal `ictdesignappkit.accounts` app; CI for lint, tests and build; a release workflow for
  PyPI trusted publishing; architecture and contribution notes.
