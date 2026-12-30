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


@dataclass(frozen=True, slots=True)
class Question:
    """A question as the page shows it, asked when its ``step`` is over. It never has the answer."""

    name: str
    text: str
    step: str
    among: str = ""  # the kind of part to pick from
    any_one: bool = False  # one part is the whole answer


def questions(told: Iterable[Any], steps: Iterable[Step]) -> list[Question]:
    """The questions a page asks, in the order of the steps, and nothing that gives them away.

    ``told`` has them as dicts or as the library's ``draw.questions.Question``. Each names the
    ``step`` it is asked after, one question to a step.

    >>> hall = steps([{"name": "Pods", "start_s": 0, "end_s": 4}])
    >>> ask = {"name": "row", "text": "Pick a row", "step": "Pods", "parts": ["row:A"]}
    >>> questions([ask], hall)
    [Question(name='row', text='Pick a row', step='Pods', among='', any_one=False)]
    """
    order = {s.name: n for n, s in enumerate(steps)}
    asked: dict[str, Question] = {}
    for q in told:
        step = str(_get(q, "step") or "")
        name = str(_get(q, "name", ""))
        if step not in order:
            raise ValueError(f"Question {name!r} is asked after {step!r}, which is no step.")
        if step in asked:
            raise ValueError(f"Step {step!r} has two questions; give each a step of its own.")
        asked[step] = Question(
            name=name,
            text=str(_get(q, "text", "")),
            step=step,
            among=str(_get(q, "among") or ""),
            any_one=bool(_get(q, "any_one")),
        )
    return sorted(asked.values(), key=lambda q: order[q.step])
