"""Shared Django apps for the ICT Design sites.

Two apps, installed separately: ``ictdesignappkit.ui`` (layouts, templates, static files,
template tags and middleware; no models) and ``ictdesignappkit.accounts`` (kept minimal for
now). The kit never imports from a site, and it holds no course logic.
"""

from importlib import metadata

__version__ = metadata.version("ictdesignappkit")
