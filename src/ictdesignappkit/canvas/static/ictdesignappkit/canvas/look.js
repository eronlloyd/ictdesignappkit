/* Look closer at a drawing that is worked on: buttons, Ctrl with the wheel, and dragging an empty place.
 *
 * Only the drawing's viewBox changes, so canvas.js goes on working in the drawing's own units, and a
 * small move of the pointer is a smaller move in the drawing.
 *
 * What it needs on the page:
 *   [data-canvas-look]   holds the drawing, one <svg>. Give it a tabindex, so that the keys reach it
 *   [data-canvas-zoom]   a button: "in", "out" or "all". Its aria-controls is the id of what it looks at
 * While a drawing isn't shown whole, its holder has the class is-close. When the drawing is made again, the
 * view stays where it was. canvas.js reads the whole drawing's view from data-canvas-whole on the <svg>. */

const MOST = 40; // times
const BY = 1.6; // for a button or a key
const looks = new WeakMap(); // a holder to {svg, whole, view}: the last two as [x, y, width, height]

const closeUp = (look) => look.view[2] < look.whole[2] * 0.999;

function lookOf(holder) {
  const svg = holder && holder.querySelector("svg"), before = looks.get(holder);
  if (!svg || (before && before.svg === svg)) return svg ? before : null;
  const { x, y, width, height } = svg.viewBox.baseVal || {};
  if (!width || !height) return null;
  const whole = [x, y, width, height], look = { svg, whole, view: whole };
  svg.dataset.canvasWhole = whole.join(" ");
  looks.set(holder, look);
  if (before && closeUp(before)) see(holder, look, before.view);
  else holder.classList.remove("is-close");
  return look;
}

// A view of the same shape as the whole, and never past its edges.
function see(holder, look, [x, y, wide]) {
  const [x0, y0, w0, h0] = look.whole, w = Math.min(Math.max(wide, w0 / MOST), w0), h = w * h0 / w0;
  look.view = [Math.min(Math.max(x, x0), x0 + w0 - w), Math.min(Math.max(y, y0), y0 + h0 - h), w, h];
  look.svg.setAttribute("viewBox", look.view.join(" "));
  holder.classList.toggle("is-close", closeUp(look));
}

const middle = ({ view: [x, y, w, h] }) => [x + w / 2, y + h / 2];

function closer(holder, look, by, [px, py]) { // the place at px, py stays where it is
  const [x, y, w] = look.view, to = Math.min(Math.max(w / by, look.whole[2] / MOST), look.whole[2]);
  see(holder, look, [px + (x - px) * to / w, py + (y - py) * to / w, to]);
}

const zoom = {
  in: (holder, look) => closer(holder, look, BY, middle(look)),
  out: (holder, look) => closer(holder, look, 1 / BY, middle(look)),
  all: (holder, look) => see(holder, look, look.whole),
};

const holderOf = (target) => target.closest && target.closest("[data-canvas-look]");

function placeOf(look, { clientX, clientY }) {
  const p = new DOMPoint(clientX, clientY).matrixTransform(look.svg.getScreenCTM().inverse());
  return [p.x, p.y];
}

document.addEventListener("click", ({ target }) => {
  const button = target.closest("[data-canvas-zoom]");
  const holder = button && document.getElementById(button.getAttribute("aria-controls")), look = holder && lookOf(holder);
  if (look) zoom[button.dataset.canvasZoom](holder, look);
});

document.addEventListener("wheel", (event) => {
  if (!event.ctrlKey && !event.metaKey) return; // a plain wheel scrolls the page
  const holder = holderOf(event.target), look = holder && lookOf(holder);
  if (!look) return;
  event.preventDefault();
  closer(holder, look, Math.exp(-Math.max(-60, Math.min(60, event.deltaY)) * 0.01), placeOf(look, event));
}, { passive: false });

// --- dragging ---

let pan = null;

// A part that canvas.js would take hold of moves itself.
function moves(target) {
  const form = document.querySelector("[data-canvas-moves]");
  const part = form && target.closest(form.dataset.canvasMoves);
  return Boolean(part && part.closest("[data-canvas]"));
}

document.addEventListener("pointerdown", (event) => {
  const holder = event.button === 0 && event.isPrimary && holderOf(event.target), look = holder && lookOf(holder);
  if (!look || !closeUp(look) || !look.svg.contains(event.target)) return;
  if (document.body.classList.contains("canvas-carrying") || moves(event.target)) return;
  pan = { holder, look, view: look.view, x: event.clientX, y: event.clientY, scale: 1 / look.svg.getScreenCTM().a, id: event.pointerId };
});

document.addEventListener("pointermove", (event) => {
  if (!pan || event.pointerId !== pan.id) return;
  const dx = event.clientX - pan.x, dy = event.clientY - pan.y, { holder, look, view: [x, y, w], scale } = pan;
  if (!pan.moved && Math.hypot(dx, dy) < 5) return;
  pan.moved = true;
  document.body.classList.add("canvas-panning");
  see(holder, look, [x - dx * scale, y - dy * scale, w]);
});

function end(event) {
  if (!pan || event.pointerId !== pan.id) return;
  const { moved } = pan;
  pan = null;
  document.body.classList.remove("canvas-panning");
  if (!moved) return;
  // The click that ends a drag picks nothing. A drag that ends elsewhere has no click.
  const settled = new AbortController(), once = { capture: true, signal: settled.signal };
  window.addEventListener("click", (click) => { click.preventDefault(); click.stopImmediatePropagation(); settled.abort(); }, once);
  window.addEventListener("pointerdown", () => settled.abort(), once);
}
document.addEventListener("pointerup", end);
document.addEventListener("pointercancel", end);
document.addEventListener("touchmove", (event) => { if (pan && event.cancelable) event.preventDefault(); }, { passive: false });
document.addEventListener("dragstart", (event) => { if (pan) event.preventDefault(); });

// --- the keyboard ---

const KEYS = { "+": "in", "=": "in", "-": "out", 0: "all" };
const ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

document.addEventListener("keydown", (event) => {
  const holder = event.target, look = holder.matches("[data-canvas-look]") && lookOf(holder);
  if (!look || event.ctrlKey || event.metaKey || event.altKey) return;
  const arrow = closeUp(look) && ARROWS[event.key]; // all of it shows: the page scrolls
  if (KEYS[event.key]) zoom[KEYS[event.key]](holder, look);
  else if (arrow) see(holder, look, [look.view[0] + arrow[0] * look.view[2] / 8, look.view[1] + arrow[1] * look.view[3] / 8, look.view[2]]);
  else return;
  event.preventDefault();
});

// A part that gets the focus by keyboard, out of sight, comes into sight. One that is pressed stays put.
document.addEventListener("focusin", ({ target }) => {
  const holder = holderOf(target), look = holder && target !== holder && lookOf(holder);
  if (!look || !closeUp(look) || !look.svg.contains(target) || !target.matches(":focus-visible")) return;
  const box = target.getBoundingClientRect(), sheet = look.svg.getBoundingClientRect();
  if (box.right > sheet.left && box.left < sheet.right && box.bottom > sheet.top && box.top < sheet.bottom) return;
  const [x, y] = placeOf(look, { clientX: box.x + box.width / 2, clientY: box.y + box.height / 2 });
  see(holder, look, [x - look.view[2] / 2, y - look.view[3] / 2, look.view[2]]);
});

const all = () => document.querySelectorAll("[data-canvas-look]").forEach(lookOf);
new MutationObserver(all).observe(document.body, { childList: true, subtree: true });
all();
