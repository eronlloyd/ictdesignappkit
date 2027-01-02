# Canvas

Drag something from a palette onto a drawing the library made, or move a part of it. This is an alpha: names may change.
The plan is in [#3](https://github.com/eronlloyd/ictdesignappkit/issues/3).

## Who does what

| Part | Owns |
| --- | --- |
| The library, in Python | The drawing, where a thing comes to rest, every rule |
| HTMX and templates | The palette, the form a drop sends, the question a warning asks |
| `canvas.js` | The pointer and arrow keys, the ghost, sending the form |

They meet at one form. `canvas.js` fills its `tool`, `x`, `y` and `reach`, asks the site's snap address
with every field of the form, shows the answer, and submits the same form on a drop. So what was
shown is what is sent, and the server works it out again.

## Put it on a page

Add `ictdesignappkit.canvas` to `INSTALLED_APPS`. Mark the element that holds the drawing with
`data-canvas`, load the two files, and include the palette:

```django
<link rel="stylesheet" href="{% static 'ictdesignappkit/canvas/canvas.css' %}">
<script type="module" src="{% static 'ictdesignappkit/canvas/canvas.js' %}"></script>
{% include "ictdesignappkit/canvas/palette.html" with snap="/room/snap" drop="/room/drop" %}
<div data-canvas>{{ svg }}</div>
```

`tools` in the context is what the palette holds:

```python
from ictdesignappkit.canvas import Tool

tools = [Tool("rack", "Two-post rack", detail="45U"), Tool("panel", "Electrical panel")]
print([t.label for t in tools])
```

```text
['Two-post rack', 'Electrical panel']
```

## The two views

**Snap** answers a GET with JSON: `box`, the corners of the thing in the drawing's units; `why`, what it
caught, in words; and `problems`, each with a `message`. Or it gives an `error` in words. A problem about a
space, such as an aisle that is too narrow, can have that `space` (its corners) and a `measure` ("1,729 mm, at
least 1,829 mm"): the space is outlined with the words in it. The library's `spaces.placing.Problem` has the
space as `space_mm`, and `spaces.problem_marks.measure` writes the words, in release 0.7. `x` and `y`
are where the middle of the thing is held, and `reach` how near an edge must be to catch.

**Drop** answers a POST with HTML for `data-canvas-answer`. When the place breaks a rule, answer with
`ictdesignappkit/canvas/keep.html`: it warns, doesn't block, and asks for a reason. Give it `what`,
`problems`, `action` and `kept`, the values to send again with the `reason`. Check the reason is there on
the server too.

When one of the problems is a code requirement, also give it `requirement`. It then asks who approved it, in
`approved_by`, which may come back empty: the approval can come later, so keep the design's list of what
still needs one.

## Move what is in the drawing

Include the form for it, with the selector of the parts that move. It works beside the palette
(`palette=True`) or alone:

```django
{% include "ictdesignappkit/canvas/moves.html" with parts='[data-kind="item"]' snap="/room/where" drop="/room/move" %}
```

The two views are as above, with `name` in place of `tool`: the part's `data-name`. `x` and `y` are where its
middle is held. A click on a part is still a click, and the page's own scripts get it.

A floor plan from the library draws a row twice, its cabinets on one layer and its name on another. Leave the
names out of the selector: `[data-kind="row"]:not([data-layer$="/labels"] *)`. What is drawn over a part, such
as trays and names, catches the press, so give those layers `pointer-events: none` while parts can be moved.

When a part is taken hold of, `canvas.js` sends `canvas:grab` on the document. Change its `detail` to say
more, or prevent the event to keep the part where it is:

| Field | What it is |
| --- | --- |
| `part`, `name` | The element, and the name that the form sends for it |
| `parts` | The elements shown moving: add those that go along |
| `along` | `"xy"`, or `"x"` or `"y"` for a part that moves one way only |
| `step` | How far an arrow key moves it, in the drawing's units; six pixels unless given |
| `ready` | A promise. When it is kept, `canvas:move` is sent once more, for places that came late |

This moves a row of cabinets across a hall, with the rows in line with it:

```js
let held = null;
document.addEventListener("canvas:grab", ({ detail }) => {
  held = null;
  detail.along = "y";
  detail.parts = [...document.querySelectorAll(`[data-line="${detail.part.dataset.line}"]`)];
  detail.ready = fetch(`/hall/places?name=${detail.name}`).then((r) => r.json()).then((places) => { held = places; });
});
```

## Keeping up with the pointer

Asking the server on every move lags on a slow connection. A page that has the places a thing could stop
at can answer itself. `canvas.js` sends `canvas:move` on the document for each move, with `tool` or `name`, `x`,
`y` and `reach` in its `detail`. Set `detail.rest` to the `box` where it would stop, in the same turn:

```js
document.addEventListener("canvas:move", ({ detail }) => {
  detail.rest = { box: nearest(detail) };  // yours, from a list the library made
});
```

The library's `spaces.snapping`, in release 0.7, has a script that picks the place from such a list.

The box is drawn at once. The snap address is asked for what is wrong there when the thing has been still
for a moment, and the drop is worked out on the server as before. Leave `rest` alone to have the server
asked on every move.

## A page that answers for itself

A page that holds the design, in a worker say, needs no views. Leave out `snap` and `drop`. Before each
question `canvas.js` sends `canvas:ask`, with the same `detail` as `canvas:move`: set `detail.answer` to what the
snap address would have said, or to a promise of it. For a drop, listen for the form's `submit`:

```js
document.addEventListener("canvas:ask", ({ detail }) => {
  detail.answer = ask(detail);  // yours: a promise of {box, why, problems}
});
document.querySelector("[data-canvas-moves]").addEventListener("submit", (event) => {
  event.preventDefault();
  move(new FormData(event.target));  // yours
});
```

The ghost stays in sight after a drop until the drawing is replaced or something is put in
`data-canvas-answer`, so do one of them also when the move fails.

With several drawings on a page, each in its own `data-canvas`, a part moves in the one that holds it. A tool
from the palette goes to the first.

## Look closer

On a large plan a pixel is many millimeters. Load `look.js`, mark the element that holds the drawing with
`data-canvas-look` and an `id`, and include the buttons:

```django
<script type="module" src="{% static 'ictdesignappkit/canvas/look.js' %}"></script>
{% include "ictdesignappkit/canvas/look.html" with controls="plan" %}
<div id="plan" data-canvas data-canvas-look tabindex="0" role="region" aria-label="Plan">{{ svg }}</div>
```

**Zoom in**, **Zoom out** and **Whole drawing** work at any moment, and so does the wheel with Ctrl (Cmd on a
Mac). Once zoomed in, drag an empty place to move about, or any part that doesn't move itself. With the focus
on the drawing, `+`, `-` and `0` do what the buttons do, and the arrow keys move about. A part that gets the
focus out of sight is brought into sight. When the drawing is made again, after a drop, the view stays.

It works with or without `canvas.js`, and with several drawings on a page. The player has its own zoom.

## By keyboard

Press a palette button with Enter, move with the arrow keys (Shift for bigger steps), press Enter to
place it or Escape to stop. A part of the drawing that can have the focus moves with the arrow keys in the same
way. What is caught and what is wrong is in a status line that screen readers
read. Give the page a form that adds the same things by typing as well.
