# Canvas

Drag something from a palette onto a drawing the library made. This is an alpha: names may change.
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
caught, in words; and `problems`, each with a `message`. Or it gives an `error` in words. `x` and `y`
are where the middle of the thing is held, and `reach` how near an edge must be to catch.

**Drop** answers a POST with HTML for `data-canvas-answer`. When the place breaks a rule, answer with
`ictdesignappkit/canvas/keep.html`: it warns, doesn't block, and asks for a reason. Give it `what`,
`problems`, `action` and `kept`, the values to send again with the `reason`. Check the reason is there on
the server too.

When one of the problems is a code requirement, also give it `requirement`. It then asks who approved it, in
`approved_by`, which may come back empty: the approval can come later, so keep the design's list of what
still needs one.

## Keeping up with the pointer

Asking the server on every move lags on a slow connection. A page that has the places a thing could stop
at can answer itself. `canvas.js` sends `canvas:move` on the document for each move, with `tool`, `x`, `y`
and `reach` in its `detail`. Set `detail.rest` to the `box` where it would stop, in the same turn:

```js
document.addEventListener("canvas:move", ({ detail }) => {
  detail.rest = { box: nearest(detail) };  // yours, from a list the library made
});
```

The box is drawn at once. The snap address is asked for what is wrong there when the thing has been still
for a moment, and the drop is worked out on the server as before. Leave `rest` alone to have the server
asked on every move.

## By keyboard

Press a palette button with Enter, move with the arrow keys (Shift for bigger steps), press Enter to
place it or Escape to stop. What is caught and what is wrong is in a status line that screen readers
read. Give the page a form that adds the same things by typing as well.
