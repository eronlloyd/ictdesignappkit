/* Carry a tool from the palette onto a drawing, or a part of the drawing to another place in it.
 *
 * What it does, in order:
 *   1. pick up  - a press on a palette button starts carrying that tool; dragging a part, or an arrow
 *                 key while it has the focus, starts carrying that part;
 *   2. ask      - each move fills the form and asks the server where it would rest. A page
 *                 that knows the places already answers `canvas:move` itself, and the server is asked
 *                 only once the tool rests;
 *   3. show     - the answer is drawn as a ghost (blue, or red when a rule is broken) and said;
 *   4. drop     - the form is sent, exactly as it was last asked about. HTMX does the rest.
 *
 * It decides nothing about the design: every size, place and problem comes from the server. If this
 * file is wrong, the worst it can do is show or send the wrong place, and the server checks that too.
 *
 * What it needs on the page:
 *   [data-canvas]          holds the drawing, one <svg>. A page can have several: a part moves in its
 *                          own, and a tool goes to the first
 *   [data-canvas-form]     the palette's form, with fields tool, x, y and reach
 *   [data-canvas-tool]     a palette button
 *   [data-canvas-moves]    the form for parts that can be moved, with fields name, x, y and reach. Its
 *                          value is the selector of those parts
 *   [data-canvas-said]     a line that is read out
 *   [data-canvas-answer]   where the server's answer to a drop goes
 * (A page has the palette's form, the form for parts, or both.)
 * A page hears `canvas:grab` when a part is taken hold of, and may change its `detail`: the `name` that the
 * form sends, the `parts` that are shown moving, the axes it moves `along` ("x", "y" or "xy"), the `step` of
 * an arrow key in the drawing's units, and `ready`, a promise to wait for before `canvas:move` is sent again.
 * If it prevents the event, the part stays.
 * A page answers `canvas:move` by setting `detail.rest` to {box: [x0, y0, x1, y1]} for the `tool`
 * or `name`, `x`, `y` and `reach` in its `detail`.
 * A page that can answer for the server hears `canvas:ask`, with the same `detail`, and sets `detail.answer`
 * to what the snap address would say, or a promise of it.
 * The snap address answers {box: [x0, y0, x1, y1], why: [text], problems: [{message}]} or {error}. A problem can
 * have a `space`, [x0, y0, x1, y1], to outline with the ghost, and a `measure`, a few words to write in it. */

const CATCH_PX = 12; // how near the pointer must be, on screen, to catch an edge
const WORDS_PX = 14; // how tall the words in a space are
const STEP_PX = 6; // how far an arrow key moves; five times as far with Shift
const REST_MS = 80; // how long a tool is still before asking, when the page shows the places itself
const ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

const find = (name) => document.querySelector(`[data-canvas${name}]`);

let canvas = null; // the one that holds the part being moved; a tool goes to the page's first
const drawing = () => (canvas && canvas.isConnected ? canvas.querySelector("svg") : document.querySelector("[data-canvas] svg"));

let carried = null; // {button or part, form, x, y, reach, over, dragging}: what is being carried, and where
let ghost = null;
let asking = false;
let resting = 0; // the timer until it has rested
let last = null; // the button or part that was carried last
let refocus = ""; // the id of a part moved by keyboard, to go back to in the new drawing

// --- places: from the screen to the drawing, which is in mm ---

const mmPerPixel = () => 1 / drawing().getScreenCTM().a;

function placeOf(event) {
  const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(drawing().getScreenCTM().inverse());
  return [p.x, p.y];
}

function isOver(event) {
  const box = drawing().getBoundingClientRect();
  return event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
}

// The whole drawing, also while look.js shows a part of it.
function wholeView() {
  const { canvasWhole } = drawing().dataset;
  if (!canvasWhole) return drawing().viewBox.baseVal;
  const [x, y, width, height] = canvasWhole.split(" ").map(Number);
  return { x, y, width, height };
}

// --- 1. pick up, and put down ---

function pickUp(button) {
  putDown();
  canvas = null;
  if (!drawing()) return;
  const view = drawing().viewBox.baseVal;
  carried = { button, form: find("-form"), x: view.x + view.width / 2, y: view.y + view.height / 2, reach: 0, over: false, dragging: false };
  last = button;
  button.setAttribute("aria-pressed", "true");
  document.body.classList.add("canvas-carrying");
  document.dispatchEvent(new CustomEvent("canvas:pickup"));
}

// Where parts are in the drawing, whatever groups they are drawn in.
function boxOf(part) {
  const local = part.getBBox();
  const to = drawing().getScreenCTM().inverse().multiply(part.getScreenCTM());
  const corners = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([i, j]) =>
    new DOMPoint(local.x + i * local.width, local.y + j * local.height).matrixTransform(to));
  const xs = corners.map((p) => p.x), ys = corners.map((p) => p.y);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

const partUnder = (target) => {
  const form = find("-moves");
  const part = form && target.closest && target.closest(form.dataset.canvasMoves);
  return part && part.closest("[data-canvas] svg") ? part : null;
};

// Take hold of a part. It is put down again if it isn't dragged, so a click on it stays a click.
function grab(part) {
  putDown();
  canvas = part.closest("[data-canvas]");
  const detail = { part, name: part.dataset.name || "", parts: [part], along: "xy", step: 0, ready: null };
  if (!document.dispatchEvent(new CustomEvent("canvas:grab", { detail, cancelable: true }))) return;
  const boxes = detail.parts.map(boxOf);
  const box = [0, 1, 2, 3].map((i) => (i < 2 ? Math.min : Math.max)(...boxes.map((b) => b[i])));
  const home = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2];
  const { name, along, step } = detail;
  const held = { part, name, along, step, boxes, box, home, form: find("-moves"), x: home[0], y: home[1], reach: 0, over: false, dragging: false };
  carried = held;
  last = part;
  Promise.resolve(detail.ready).then(() => { if (carried === held && held.over) moved(); }, () => {});
}

function putDown() {
  clearTimeout(resting);
  if (carried && carried.button) carried.button.setAttribute("aria-pressed", "false");
  carried = null;
  document.body.classList.remove("canvas-carrying");
  hide();
}

// --- 2. ask ---

function fill() {
  const { elements } = carried.form;
  if (carried.button) elements.tool.value = carried.button.dataset.canvasTool;
  else elements.namedItem("name").value = carried.name;
  elements.x.value = carried.x.toFixed(1);
  elements.y.value = carried.y.toFixed(1);
  elements.reach.value = carried.reach.toFixed(1);
}

// It moved, or something about it changed.
function moved() {
  const { x, y, reach, button, part, name = "" } = carried;
  if (part && !part.isConnected) { putDown(); return; } // the drawing was made again meanwhile
  const detail = { tool: button ? button.dataset.canvasTool : "", name, x, y, reach, rest: null };
  document.dispatchEvent(new CustomEvent("canvas:move", { detail }));
  if (!detail.rest) {
    carried.rest = "";
    // Until the first answer, a part is shown where it is held.
    if (part && !ghost) draw({ box: carried.box.map((at, i) => at + (i % 2 ? y - carried.home[1] : x - carried.home[0])) });
    ask();
    return;
  }
  const rest = detail.rest.box.join();
  if (rest === carried.rest && ghost) return; // the answer that is shown still holds
  carried.rest = rest;
  draw(detail.rest);
  clearTimeout(resting);
  resting = setTimeout(ask, REST_MS);
}

// The page's own answer, if it gives one, or else the server's.
async function answerTo(form, now) {
  const { x, y, reach, button, name = "" } = carried;
  const detail = { tool: button ? button.dataset.canvasTool : "", name, x, y, reach, answer: null };
  document.dispatchEvent(new CustomEvent("canvas:ask", { detail }));
  const own = await detail.answer;
  if (own) return own;
  if (!form.dataset.canvasSnap) throw new Error("no snap address");
  return fetch(`${form.dataset.canvasSnap}?${now}`).then((r) => r.json());
}

// One question at a time: moves made meanwhile are asked about once it is answered.
async function ask() {
  if (asking) return;
  asking = true;
  let was = "";
  while (carried && carried.over) {
    fill();
    const { form } = carried;
    const now = new URLSearchParams(new FormData(form)).toString();
    if (now === was) break;
    was = now;
    const { rest } = carried;
    const answer = await answerTo(form, now).catch(() => ({ error: form.dataset.canvasSnap ? "The server didn't answer." : "There was no answer." }));
    if (carried && carried.over && carried.rest === rest) show(answer); // or it has left that place
  }
  asking = false;
}

// --- 3. show ---

function hide() {
  if (ghost) ghost.remove();
  ghost = null;
  if (find("-said")) find("-said").textContent = "";
}

function show(answer) {
  const { why = [], problems = [], error } = answer;
  draw(answer);
  const lines = [why.join(", "), ...problems.map((p) => p.message)].filter(Boolean);
  find("-said").textContent = error || lines.map((line) => line.replace(/\.?$/, ".")).join(" ");
}

function draw({ box, problems = [] }) {
  hide();
  if (!box) return;
  const svgns = "http://www.w3.org/2000/svg";
  ghost = document.createElementNS(svgns, "g");
  ghost.setAttribute("class", problems.length ? "canvas-ghost is-bad" : "canvas-ghost");
  // Parts that move together are each drawn, as far from the first place as their common box is.
  const all = (carried && carried.boxes) || [box];
  const by = [0, 1].map((i) => box[i] - Math.min(...all.map((b) => b[i])));
  for (const [x0, y0, x1, y1] of all) {
    const rect = document.createElementNS(svgns, "rect");
    for (const [k, v] of Object.entries({ x: x0 + by[0], y: y0 + by[1], width: x1 - x0, height: y1 - y0 })) rect.setAttribute(k, v);
    ghost.append(rect);
  }
  for (const { space, measure } of problems) {
    if (!space) continue;
    const [x0, y0, x1, y1] = space;
    const part = (tag, named) => {
      const el = document.createElementNS(svgns, tag);
      for (const [k, v] of Object.entries({ class: "canvas-space", ...named })) el.setAttribute(k, v);
      ghost.append(el);
      return el;
    };
    part("rect", { x: x0, y: y0, width: x1 - x0, height: y1 - y0 });
    // In the middle of what is in view, which is less than the whole space when it is zoomed.
    const view = drawing().viewBox.baseVal;
    const [x, y] = [[x0, x1, view.x, view.x + view.width], [y0, y1, view.y, view.y + view.height]]
      .map(([from, to, low, high]) => (Math.max(from, low) + Math.min(to, high)) / 2);
    if (measure) part("text", { x, y, "font-size": WORDS_PX * mmPerPixel(), "text-anchor": "middle", "dominant-baseline": "central" }).textContent = measure;
  }
  drawing().append(ghost);
}

// --- 4. drop ---

function drop() {
  fill();
  const { form, part, dragging } = carried;
  refocus = part && !dragging ? part.dataset.id || "" : "";
  const left = ghost; // it stays in sight until the server has answered
  ghost = null;
  putDown();
  ghost = left;
  form.requestSubmit();
}

// Once the answer is in, the ghost stays only while it asks for a reason.
new MutationObserver((changes) => {
  const answer = find("-answer");
  const answered = answer && changes.some((c) => answer.contains(c.target));
  if (answered && ghost && !carried && !answer.querySelector("[data-canvas-forget]")) hide();
  if (!refocus || !drawing() || last.isConnected) return;
  const again = drawing().querySelector(`[data-id="${CSS.escape(refocus)}"]`);
  refocus = "";
  if (again && document.activeElement === document.body) again.focus();
}).observe(document.body, { childList: true, subtree: true });

// --- the pointer ---

// These listen on the window, before the page's own scripts, so that placing a tool doesn't also
// select or drag what is under it.
const early = { capture: true };
const stop = (event) => { event.preventDefault(); event.stopPropagation(); };

window.addEventListener("pointerdown", (event) => {
  if (carried && carried.part) putDown(); // one being moved by keyboard
  const button = event.target.closest("[data-canvas-tool]");
  const part = !button && !carried && event.button === 0 && partUnder(event.target);
  if (button && event.button === 0) {
    pickUp(button);
    if (!carried) return;
    carried.dragging = true;
    carried.from = [event.clientX, event.clientY];
    if (button.hasPointerCapture(event.pointerId)) button.releasePointerCapture(event.pointerId);
  } else if (carried && event.target.closest("[data-canvas]")) stop(event);
  else if (part) {
    grab(part);
    if (!carried) return;
    const [x, y] = placeOf(event);
    Object.assign(carried, { dragging: true, pointer: event.pointerId, from: [event.clientX, event.clientY], grip: [x - carried.x, y - carried.y] });
  }
}, early);

window.addEventListener("pointermove", (event) => {
  if (!carried || !drawing()) return;
  if (carried.part && event.pointerId !== carried.pointer) return;
  const [x, y] = carried.from || [];
  if (carried.dragging && !carried.moved && Math.hypot(event.clientX - x, event.clientY - y) < 5) return;
  carried.moved = true;
  carried.over = isOver(event);
  if (!carried.over) { hide(); return; }
  [carried.x, carried.y] = placeOf(event);
  if (carried.part) {
    document.body.classList.add("canvas-carrying");
    const { grip, home, along } = carried;
    const by = [carried.x - grip[0] - home[0], carried.y - grip[1] - home[1]];
    const one = Math.abs(by[0]) > Math.abs(by[1]) ? "x" : "y"; // Shift keeps it to one direction
    const on = event.shiftKey && along === "xy" ? one : along;
    carried.x = home[0] + (on.includes("x") ? by[0] : 0);
    carried.y = home[1] + (on.includes("y") ? by[1] : 0);
  }
  carried.reach = event.altKey ? 0 : CATCH_PX * mmPerPixel(); // Alt catches nothing
  moved();
}, early);

window.addEventListener("pointerup", (event) => {
  if (!carried || !carried.dragging) return;
  if (carried.part) {
    if (event.pointerId !== carried.pointer) return;
    if (!carried.moved) { putDown(); return; } // a click on it
    swallowClick();
    if (carried.over && isOver(event)) drop();
    else putDown();
    return;
  }
  carried.dragging = false;
  if (!carried.moved) return; // a press, not a drag: it is carried until placed
  if (carried.over && isOver(event)) drop();
  else putDown();
}, early);

// The click that ends a drag doesn't select the part. A drag that ends elsewhere has none.
function swallowClick() {
  const settled = new AbortController();
  const { signal } = settled;
  window.addEventListener("click", (event) => { stop(event); event.stopImmediatePropagation(); settled.abort(); }, { ...early, signal });
  window.addEventListener("pointerdown", () => settled.abort(), { ...early, signal });
}

window.addEventListener("pointercancel", () => { if (carried) putDown(); }, early);

window.addEventListener("click", (event) => {
  if (event.target.closest("[data-canvas-forget]")) {
    find("-answer").replaceChildren();
    hide();
    if (last && last.isConnected) last.focus();
    return;
  }
  const button = event.target.closest("[data-canvas-tool]");
  if (button && event.detail === 0) startWithKeys(button); // pressed with Enter or Space
  else if (carried && event.target.closest("[data-canvas]")) {
    stop(event);
    if (carried.over) drop();
  }
}, early);

// --- the keyboard ---

function startWithKeys(button) {
  pickUp(button);
  if (!carried) return;
  carried.over = true;
  moved();
}

window.addEventListener("keydown", (event) => {
  const part = !carried && ARROWS[event.key] && !(event.ctrlKey || event.metaKey || event.altKey) && partUnder(event.target);
  if (part) {
    grab(part);
    const across = ["ArrowLeft", "ArrowRight"].includes(event.key) ? "x" : "y";
    if (carried && !carried.along.includes(across)) putDown(); // it doesn't go that way: the page scrolls
  }
  if (!carried) return;
  if (event.key === "Escape") { stop(event); putDown(); return; }
  if (event.target.closest("input, select, textarea")) return; // those have their own keys
  if (event.key === "Enter" && carried.over && !carried.dragging) { stop(event); drop(); return; }
  if (!ARROWS[event.key]) return;
  stop(event);
  if (carried.part && carried.dragging) return;
  const { along = "xy" } = carried;
  const step = (carried.step || STEP_PX * mmPerPixel()) * (event.shiftKey ? 5 : 1);
  const view = wholeView();
  const [dx, dy] = ARROWS[event.key].map((d, i) => (along.includes("xy"[i]) ? d : 0));
  carried.x = Math.min(Math.max(carried.x + dx * step, view.x), view.x + view.width);
  carried.y = Math.min(Math.max(carried.y + dy * step, view.y), view.y + view.height);
  carried.reach = 0; // or small steps could never leave an edge
  carried.over = true;
  moved();
}, early);

// A changed field, such as the way it faces, changes the answer.
document.addEventListener("change", (event) => { if (carried && event.target.closest("form") === carried.form) moved(); });
