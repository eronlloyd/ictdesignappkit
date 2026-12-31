"""Template tags for the kit's layouts: ``{% load appkit %}``."""

from importlib import metadata

from django import template

from ..live import marks
from ..player import questions as player_questions
from ..player import steps as player_steps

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


@register.inclusion_tag("ictdesignappkit/player/player.html", takes_context=True)
def player(
    context,
    src,
    steps,
    label,
    moments=(),
    stops=False,
    questions=(),
    check="",
    detail="",
    detail_kind="",
    detail_scale=0,
) -> dict:
    """Controls for the animated drawing at ``src``, step by step, with ``questions`` to answer on
    it, whose answers go to the address ``check``. The address ``detail`` gives what is inside a
    part of the kind ``detail_kind``, for those in view at 1:``detail_scale`` and closer."""
    if questions and not check:
        raise ValueError("Give check, the address that answers go to.")
    if detail and not (detail_kind and detail_scale > 0):
        raise ValueError("Give detail_kind and detail_scale with detail.")
    told = player_steps(steps, moments)
    return {
        "src": src,
        "steps": told,
        "label": label,
        "stops": stops,
        "questions": player_questions(questions, told),
        "check": check,
        "detail": detail,
        "detail_kind": detail_kind,
        "detail_scale": detail_scale,
        "csrf_token": context.get("csrf_token"),
    }
