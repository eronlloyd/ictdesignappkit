"""Template tags for the kit's layouts: ``{% load appkit %}``."""

from importlib import metadata

from django import template

from ..live import marks

register = template.Library()


@register.simple_tag
def appkit_version() -> str:
    """The installed ictdesignappkit version, for a page footer."""
    return metadata.version("ictdesignappkit")


@register.simple_tag
def library_version() -> str:
    """The installed ictdesign library version, for a page footer."""
    return metadata.version("ictdesign")


@register.inclusion_tag("ictdesignappkit/live/problems.html")
def live_problems(problems) -> dict:
    """The live text editor's problem list, each problem's words underlined."""
    return {"marks": marks(problems or ())}
