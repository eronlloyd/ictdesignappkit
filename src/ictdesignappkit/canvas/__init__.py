"""Drag from a palette onto a drawing the library made, or drag its parts: a proof of concept (#3).

Three parts, each with one job:

* **The library** says where a thing would come to rest, what is wrong there, and draws it.
* **HTMX and templates** are everything around the drawing: the palette, the form that a drop
  sends, and the question a warning asks.
* **``canvas.js``** follows the pointer or the arrow keys and draws the ghost. It works out no
  design value: it fills the form, asks the site's snap address with those fields, shows the
  answer, and sends the same form on a drop.

A site writes two views, for the snap address and the drop. See ``docs/canvas.md``.
"""

from dataclasses import dataclass

__all__ = ["Tool"]


@dataclass(frozen=True, slots=True)
class Tool:
    """Something in the palette: its ``name``, which the form sends as ``tool``, its ``label``,
    a line of ``detail``, and a picture as SVG from the library (``draw.to_svg``)."""

    name: str
    label: str
    detail: str = ""
    svg: str = ""
