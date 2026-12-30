# Architecture

## Where things live

**Graphic assets live in the library; interaction and state live in the apps.**

- **The library**, [`ictdesign`](https://github.com/eronlloyd/ictdesign), draws every graphic
  asset: SVG drawings of equipment, ports, cords, screens, racks and plans, with the models
  they are drawn from. It writes what a page needs as data on the drawing (ids, anchors,
  states, fragments), and it holds the calculations and simulation rules (links, polarity,
  loss, checks).
- **The apps**, this kit and the sites that install it (`ictdesigntools` and
  `ictdesigntraining`), do the interaction and keep the state: they take input, call the
  library, track what changed on the server and render the result.

So the kit holds no SVG artwork of its own and no calculations. A drawing a page needs is
drawn by the library and placed by a template here.

The rule was decided on 2026-12-12 in
[ictdesigntools#84](https://github.com/eronlloyd/ictdesigntools/issues/84).

## HTMX first

Interactive UI is server-rendered HTML that HTMX updates, plus the minimum plain JavaScript
where a gesture needs it (decided on 2026-12-12 in
[ictdesigntools#79](https://github.com/eronlloyd/ictdesigntools/issues/79)). The content
security policy stays `script-src 'self'`: no inline scripts and no `'wasm-unsafe-eval'`.

A kit feature that needs more complex interaction gets its own issue and an approach decision
before any code is written. The first is the OTDR and fusion splicer device models
([ictdesigntools#83](https://github.com/eronlloyd/ictdesigntools/issues/83)).

The second is the canvas ([#3](https://github.com/eronlloyd/ictdesignappkit/issues/3)): one plain
ES module, `canvas.js`, with no framework and no build step. It follows the pointer and the arrow
keys, draws the ghost and sends a form. It never works out a design value or decides whether a
place is allowed: it asks the server ([canvas](canvas.md)).

## Boundaries

- The kit never imports from a site.
- The kit holds no course logic: no answers, graders, generator bounds, mistake detectors or
  lesson text. Those stay in `ictdesigntraining`.
- `ictdesignappkit.ui` has no models, so a site can install it without a database.
  `ictdesignappkit.accounts` holds the user model, so only a site with a database installs it.
- App labels are prefixed (`appkit_ui`, `appkit_accounts`), so they never clash with a site's
  own apps.
