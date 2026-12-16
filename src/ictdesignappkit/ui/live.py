"""The live text editor's problem list: the library's problems, ready for a template.

The library reports what is wrong with a text the same way everywhere: a ``message``, a
``hint``, the line's ``text``, the ``span`` of the words it is about and, in a text of several
lines, the ``line`` number (``ictdesign.api`` returns them as dicts; ``BuildError`` and other
line errors carry them as attributes). ``marks`` turns each into the pieces a template shows:
the line split around the words to underline. It decides nothing about the design.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Mark:
    """One problem as the editor shows it: what is wrong, how to fix it, and where."""

    message: str
    hint: str = ""
    severity: str = "error"
    line: int | None = None
    before: str = ""
    marked: str = ""
    after: str = ""


def _get(problem: Any, name: str, default: Any = None) -> Any:
    if isinstance(problem, Mapping):
        return problem.get(name, default)
    return getattr(problem, name, default)


def marks(problems: Iterable[Any]) -> list[Mark]:
    """Each problem as a ``Mark``, the line cut around its span.

    A problem with no text or span still shows its message and hint. A span past the end of its
    line is cut to the line.

    >>> [m] = marks([{"message": "“OM6” is not a cable type.", "hint": "Did you mean OM5?",
    ...               "text": "2 x LC/UPC -> 2 x LC/UPC, OM6, 3 m", "span": [26, 29]}])
    >>> m.before, m.marked, m.after
    ('2 x LC/UPC -> 2 x LC/UPC, ', 'OM6', ', 3 m')
    """
    out = []
    for problem in problems:
        text = _get(problem, "text") or ""
        span = _get(problem, "span")
        before = marked = after = ""
        if text:
            start, end = span if span else (0, 0)
            start = max(0, min(int(start), len(text)))
            end = max(start, min(int(end), len(text)))
            before, marked, after = text[:start], text[start:end], text[end:]
        out.append(
            Mark(
                message=str(_get(problem, "message", "") or problem),
                hint=_get(problem, "hint", "") or "",
                severity=_get(problem, "severity", "error") or "error",
                line=_get(problem, "line"),
                before=before,
                marked=marked,
                after=after,
            )
        )
    return out
