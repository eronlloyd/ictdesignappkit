"""The steps of an animated drawing, ready for the player's template.

The library makes the animation (``ictdesign.draw.sequence``) and says when each step plays. The
player shows it with controls: ``{% player src steps label %}``. Nothing is timed or drawn here.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from .live import _get


@dataclass(frozen=True, slots=True)
class Step:
    """One step as the player shows it: from ``start_s`` to ``end_s`` of the animation."""

    name: str
    caption: str = ""
    start_s: float = 0.0
    end_s: float = 0.0
    cites: tuple[str, ...] = ()  # the documents it rests on, each with its clause


def _cite(cite: Any) -> str:
    if isinstance(cite, str):
        return cite
    return ", ".join(filter(None, (_get(cite, "reference"), _get(cite, "clause"))))


def steps(told: Iterable[Any], moments: Iterable[Any] = ()) -> list[Step]:
    """Each step with its words and when it plays.

    ``told`` has the steps in order: a ``name``, a ``caption`` and what it ``cites`` each, as dicts
    or as the library's objects. When they play is in ``moments``, one for each step, as
    ``draw.sequence.moments`` gives it, or in the steps themselves: ``start_s`` and ``end_s``.

    >>> [s] = steps([{"name": "Pods", "caption": "Two rows each.", "start_s": 0, "end_s": 4}])
    >>> s.caption, s.end_s
    ('Two rows each.', 4.0)
    """
    told = list(told)
    when = list(moments) or told
    return [
        Step(
            name=str(_get(step, "name", "")),
            caption=str(_get(step, "caption") or ""),
            start_s=float(_get(moment, "start_s", 0)),
            end_s=float(_get(moment, "end_s", 0)),
            cites=tuple(_cite(c) for c in _get(step, "cites") or ()),
        )
        for step, moment in zip(told, when, strict=True)
    ]
