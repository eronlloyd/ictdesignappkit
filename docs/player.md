# Player

Plays an animated drawing from the library step by step, on any page: play and pause, a step back
or on, a slider, speed, and a stop after each step for a class that wants to talk about it.

## On a page

```django
{% load static appkit %}
<link rel="stylesheet" href="{% static 'ictdesignappkit/css/player.css' %}">
<script src="{% static 'ictdesignappkit/js/player.js' %}" defer></script>

{% player "/hall.svg" story "How the hall is planned" moments=moments %}
```

| Argument | Default | What it is |
| --- | --- | --- |
| `src` | | The address of the animated SVG, on the page's own site |
| `steps` | | The steps in order, each with a `name`, a `caption` and what it `cites` |
| `label` | | What the animation shows, for a person who can't see it |
| `moments` | none | When each step plays, if the steps don't say |
| `stops` | `False` | Whether **Stop after each step** starts ticked |

The library makes all of it, from version 0.7. For a `sequence` and its `drawing`, `steps` is
`sequence.steps` and `moments` is `draw.sequence.moments(sequence, drawing)`. The SVG is
`draw.sequence.timeline(sequence, drawing, captions=False).svg(fonts=False)`: the captions are on
the page, where they can be read out and translated, and so are the fonts.

Steps can also be plain data:

```python
from ictdesignappkit.ui.player import steps

story = [
    {"name": "room", "caption": "Start with the room", "start_s": 0, "end_s": 2.7},
    {"name": "racks", "caption": "Then the racks", "start_s": 2.7, "end_s": 6},
]
for s in steps(story):
    print(s.caption, s.end_s)
```

```text
Start with the room 2.7
Then the racks 6.0
```

## Reading a part

Click a part of the drawing, or type its name, and the player stops, marks the part and shows what
the drawing says about it: its kind and its data. A part that is yet to come can't be clicked. A
step's documents and clauses follow its caption.

The field is named `part`, and the player sends a `player:part` event with the part's `id`, `kind`
and `data`. So a page can say more about it with HTMX alone:

```django
<div hx-get="/part/" hx-trigger="player:part from:body" hx-include="[name=part]"></div>
```

## Looking closer

**Zoom in**, **Zoom out** and **Whole drawing** look closer at any moment, and so does the wheel with
Ctrl (Cmd on a Mac). Drag to move about once zoomed in. With a part marked, **Zoom in** goes to that
part, so a keyboard reaches any place: type its name, then zoom.

Zooming pauses the animation. When it plays again, or goes to another step or moment, the view goes
back to the animation's own, so the viewer and the camera never pull at once. A viewer can look
closer at what the animation shows, but not outside it.

## How it behaves

- **Next step** and **Previous step** show what a step comes to while it is paused, and play from the
  start of a step while it plays.
- Every control works by keyboard, and the caption is read out when the step changes.
- Where a person's system asks for less motion, nothing glides: each step is shown as it ends.
- Without JavaScript the page shows the drawing, which plays by itself, and the list of steps.
- It is the element `<ict-player>`, so one that HTMX puts on the page starts too. It sends a
  `player:step` event with the `step`'s number, from 0, and its `name`.
- Each drawing keeps its own styles and ids, however many are on the page. A strict content policy
  is enough: `script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'`.
