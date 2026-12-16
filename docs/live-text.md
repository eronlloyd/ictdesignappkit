# Live text editor

A text box that redraws as you type: the tools site's assembly, channel, rack, cross-connect
and splice plan tools all use it. HTMX sends the form 200 ms after the last keystroke, the view
calls the library, and the response replaces the result: the drawing and the problem list. The
textarea is never replaced, so the caret and selection stay where they were. No
JavaScript of the kit's own runs, and without JavaScript the **Draw** button sends the same GET.

## The editor

Include the form where the input goes, and give the result an id for it to fill:

```django
{% load appkit %}
{% include "ictdesignappkit/live/editor.html" with action=request.path value=text label="Assembly" %}
<section id="result">
  {{ svg }}
  {% live_problems problems %}
</section>
```

| Variable | Default | What it is |
| --- | --- | --- |
| `action` | | The URL the form GETs, usually the tool's own page |
| `name` | `text` | The field name, and so the query parameter |
| `value` | | The text to start with |
| `label` | | The label above the box |
| `target` | `result` | The id of the element the response replaces |
| `rows`, `placeholder` | `4`, none | The box's size and its empty-box hint |
| `button_class` | none | Classes for the **Draw** button, to match the site's buttons |
| `fields` | none | A template of more inputs (a select, a checkbox) inside the form; a change to any of them sends the form, and typing sends them with the text |

The form pushes its URL (`?text=...`) into the address bar, so the page shows a link to the
result at every moment. A view that has a shorter canonical URL, such as a part number in the
path, sets the `HX-Push-Url` response header to it.

## The problem list

`{% live_problems problems %}` lists what the library found, each with its hint and its line,
the words it is about underlined. It takes the problems as `ictdesign.api` returns them, or
error objects with the same fields. `ictdesignappkit.ui.live.marks` does the cutting, for a view
or template that wants the pieces:

```python
from ictdesign import api

from ictdesignappkit.ui.live import marks

result = api.assembly("2 x LC/UPC -> 2 x LC/UPC, OM6, 3 m")
for m in marks(result["problems"]):
    print(m.message, m.hint)
    print(f"{m.before}[{m.marked}]{m.after}")
```

```text
“OM6” is not a cable type. Did you mean OM5?
2 x LC/UPC -> 2 x LC/UPC, [OM6], 3 m
```

The kit decides nothing about the design: what is a problem, and the words it points at, come
from the library.

## Styles

`ictdesignappkit/css/live.css` styles both parts, apart from `appkit.css` so a site with its own
stylesheet can link it alone: a monospace box, and a wavy underline under the marked words
(red for an error, amber for a warning). A problem at the end of a line, with an empty span,
shows a caret there.
