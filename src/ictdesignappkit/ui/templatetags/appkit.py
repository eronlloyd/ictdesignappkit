"""Template tags for the kit's layouts: ``{% load appkit %}``."""

from importlib import metadata

from django import template

register = template.Library()


@register.simple_tag
def appkit_version() -> str:
    """The installed ictdesignappkit version, for a page footer."""
    return metadata.version("ictdesignappkit")


@register.simple_tag
def library_version() -> str:
    """The installed ictdesign library version, for a page footer."""
    return metadata.version("ictdesign")
