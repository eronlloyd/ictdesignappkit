/* <ict-player>: controls for an animated drawing from the library, step by step. The page has the
 * drawing as an image and its steps as a list, which is all there is without this script. As an
 * element of its own it also starts when HTMX puts one on the page. */
(function () {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const NS = "http://www.w3.org/2000/svg";
  let made = 0;  // players on the page, to give each list of parts an id
  const words = (key) => key.replace(/[A-Z]/g, (m) => ` ${m.toLowerCase()}`).replace(/[_-]/g, " ");
  const LAST = 0.01;  // seconds before a step's end, when what it added is still there

  class Player extends HTMLElement {
    connectedCallback() {
      if (this.stage) return;
      const find = (what) => this.querySelector(what);
      this.stage = find(".player-stage");
      this.controls = find(".player-controls");
      this.caption = find(".player-caption");
      this.slider = find("input[type=range]");
      this.playing = find("[data-do=play]");
      this.steps = [...this.querySelectorAll(".player-steps li")].map((item) => ({
        item, from: Number(item.dataset.from), to: Number(item.dataset.to),
      }));
      if (!this.steps.length) return;
      this.now = 0;
      this.lasts = this.steps.at(-1).to;
      this.slider.max = this.lasts;
      this.addEventListener("click", (event) => {
        const act = event.target.closest("[data-do]");
        if (act) this[act.dataset.do]();
      });
      this.slider.addEventListener("input", () => {  // in tenths, so its last may be just before the end
        const to = Number(this.slider.value);
        this.pause();
        this.seek(this.lasts - to < 0.1 ? this.lasts : to);
      });
      find("select").addEventListener("change", () => { if (this.running) this.play(true); });
      this.load();
    }

    disconnectedCallback() { this.pause(); }

    async load() {
      const answer = await fetch(this.stage.querySelector("img").src).catch(() => null);
      if (!answer || !answer.ok) return;  // the image stays, and plays by itself
      const drawn = new DOMParser().parseFromString(await answer.text(), "image/svg+xml").documentElement;
      if (drawn.localName !== "svg") return;
      // In a shadow root, its styles and ids are its own, however many drawings are on the page.
      const styles = [...drawn.querySelectorAll("style")], sheet = new CSSStyleSheet();
      sheet.replaceSync(styles.map((s) => s.textContent).join("\n"));
      styles.forEach((s) => s.remove());
      // It never moves by itself here, so that it can also be stepped through without motion.
      for (let i = sheet.cssRules.length - 1; i >= 0; i -= 1) {
        const rule = sheet.cssRules[i];
        if (!(rule instanceof CSSMediaRule) || !rule.conditionText.includes("prefers-reduced-motion")) continue;
        const inside = rule.conditionText.includes("no-preference") ? [...rule.cssRules].map((r) => r.cssText) : [];
        sheet.deleteRule(i);
        inside.forEach((text, n) => sheet.insertRule(text, i + n));
      }
      sheet.insertRule("svg { display: block; width: 100%; height: auto; }", sheet.cssRules.length);
      const root = this.stage.attachShadow({ mode: "open" });
      sheet.insertRule(".player-mark { fill: none; stroke: #c2410c; stroke-width: 3px; vector-effect: non-scaling-stroke; pointer-events: none; }", sheet.cssRules.length);
      root.adoptedStyleSheets = [sheet];
      root.append(document.adoptNode(drawn));
      this.moves = root.getAnimations();
      this.moves.forEach((a) => a.pause());
      this.controls.hidden = false;
      this.offer(root);
      this.look();
      this.classList.add("is-ready");
      this.seek(0);
    }

    // --- its parts: click one, or type its name, to read what the drawing says about it ---
    offer(root) {
      this.root = root;
      this.panel = this.querySelector(".player-part");
      const ids = [...new Set([...root.querySelectorAll("[data-id]")].map((el) => el.dataset.id))];
      if (!ids.length) return;
      const list = this.panel.querySelector("datalist"), input = this.panel.querySelector("input");
      made += 1;
      list.id = `player-parts-${made}`;
      list.replaceChildren(...ids.map((id) => Object.assign(document.createElement("option"), { value: id })));
      input.setAttribute("list", list.id);
      input.addEventListener("input", () => this.pick(input.value ? this.named(input.value) : null, true));
      this.stage.addEventListener("click", (event) => {
        if (this.dragged) return;
        // What is under the pointer and can be seen now: a part that is yet to come is no answer.
        const under = root.elementsFromPoint(event.clientX, event.clientY).map((el) => el.closest("[data-id]"));
        this.pick(under.find((el) => el && this.seen(el)) || null);
      });
      this.panel.hidden = false;
    }

    // --- the viewer's own look, closer than the animation's: a view inside its frame, that is
    // given up as soon as the animation moves again, so the two never pull at once ---
    look() {
      this.svg = this.root.querySelector("svg");
      const { x, y, width, height } = this.svg.viewBox.baseVal;
      if (!width || !height) return;
      this.frame0 = [x, y, width, height];
      this.view = this.frame0;
      this.querySelector(".player-look").hidden = false;
      this.stage.addEventListener("wheel", (event) => {
        if (!event.ctrlKey && !event.metaKey) return;  // a plain wheel scrolls the page
        event.preventDefault();
        const [fx, fy] = this.within(event.clientX, event.clientY);
        this.closer(Math.exp(-Math.max(-60, Math.min(60, event.deltaY)) * 0.01), fx, fy, fx, fy);
      }, { passive: false });
      let from = null;
      this.stage.addEventListener("pointerdown", (event) => {
        this.dragged = false;
        if (event.button === 0 && this.view !== this.frame0) from = { x: event.clientX, y: event.clientY, view: this.view };
      });
      this.stage.addEventListener("pointermove", (event) => {
        if (!from || (!this.dragged && Math.hypot(event.clientX - from.x, event.clientY - from.y) < 5)) return;
        if (!this.dragged) this.stage.setPointerCapture(event.pointerId);
        this.dragged = true;
        const box = this.svg.getBoundingClientRect(), [x0, y0, w, h] = from.view;
        this.see([x0 - (event.clientX - from.x) / box.width * w, y0 - (event.clientY - from.y) / box.height * h, w, h]);
      });
      for (const over of ["pointerup", "pointercancel"]) this.stage.addEventListener(over, () => { from = null; });
    }

    within(x, y) {  // a place on the screen, as shares of the view's width and height
      const box = this.svg.getBoundingClientRect();
      return [(x - box.left) / box.width, (y - box.top) / box.height];
    }

    see([x, y, w, h]) {
      const [x0, y0, w0, h0] = this.frame0;
      this.view = w >= w0 * 0.999 ? this.frame0
        : [Math.min(Math.max(x, x0), x0 + w0 - w), Math.min(Math.max(y, y0), y0 + h0 - h), w, h];
      this.svg.setAttribute("viewBox", this.view.join(" "));
      this.classList.toggle("is-close", this.view !== this.frame0);
    }

    closer(by, fx, fy, tx = 0.5, ty = 0.5) {  // the place at fx, fy comes to tx, ty
      this.pause();
      const [x, y, w, h] = this.view, [, , w0, h0] = this.frame0;
      const to = Math.min(Math.max(w / by, w0 / 40), w0), high = to * h0 / w0;
      this.see([x + fx * w - tx * to, y + fy * h - ty * high, to, high]);
    }

    middle() {  // of the marked part, or null
      const mark = this.root.querySelector(".player-mark");
      if (!mark) return null;
      const box = mark.getBoundingClientRect();
      return this.within(box.left + box.width / 2, box.top + box.height / 2);
    }

    zoomin() {
      const at = this.middle();
      this.closer(1.6, ...(at && at.every((f) => f >= 0 && f <= 1) ? at : [0.5, 0.5]));
    }
    zoomout() { this.closer(1 / 1.6, 0.5, 0.5); }
    whole() { this.see(this.frame0); }

    seen(el) { return el.checkVisibility({ opacityProperty: true, visibilityProperty: true }); }

    named(id) {
      const found = [...this.root.querySelectorAll(`[data-id="${CSS.escape(id)}"]`)];
      return found.find((el) => this.seen(el)) || found[0] || null;
    }

    pick(el, typed = false) {
      this.root.querySelectorAll(".player-mark").forEach((m) => m.remove());
      const told = this.panel.querySelector("[aria-live]"), input = this.panel.querySelector("input");
      told.replaceChildren();
      if (!typed) input.value = el ? el.dataset.id : "";
      if (!el) return;
      this.pause();
      const { id, kind = "", ifcGuid, ...data } = el.dataset;
      const title = [...el.children].find((c) => c.localName === "title");
      const rows = Object.entries({ ...(title && { name: title.textContent }), ...(kind && { kind: words(kind) }), ...data });
      const list = document.createElement("dl");
      for (const [key, value] of rows) {
        const row = document.createElement("div");
        row.append(Object.assign(document.createElement("dt"), { textContent: words(key) }),
          Object.assign(document.createElement("dd"), { textContent: value }));
        list.append(row);
      }
      told.append(list);
      const box = el.getBBox(), mark = document.createElementNS(NS, "rect");
      for (const k of ["x", "y", "width", "height"]) mark.setAttribute(k, box[k]);
      mark.setAttribute("class", "player-mark");
      if (el.localName === "g") el.append(mark);
      else {
        if (el.hasAttribute("transform")) mark.setAttribute("transform", el.getAttribute("transform"));
        el.after(mark);
      }
      const at = this.view !== this.frame0 && this.middle();
      if (at && at.some((f) => f < 0 || f > 1)) this.closer(1, ...at);  // typed, and out of view
      this.dispatchEvent(new CustomEvent("player:part", { bubbles: true, detail: { id, kind, data: { ...data } } }));
    }

    at() {  // the number of the step that plays now
      const found = this.steps.findIndex((s) => this.now < s.to);
      return found < 0 ? this.steps.length - 1 : found;
    }

    seek(to) {
      if (this.view !== this.frame0) this.whole();
      this.now = Math.min(Math.max(to, 0), this.lasts);
      const at = Math.min(this.now, this.lasts - LAST) * 1000;
      this.moves.forEach((a) => { a.currentTime = at; });
      this.slider.value = this.now;
      const n = this.at();
      if (n === this.shown) return;
      this.shown = n;
      const { item } = this.steps[n], { name } = item.dataset;
      this.steps.forEach((s) => s.item.toggleAttribute("aria-current", false));
      item.setAttribute("aria-current", "step");
      this.caption.textContent = item.textContent;
      this.slider.setAttribute("aria-valuetext", `Step ${n + 1} of ${this.steps.length}`);
      this.dispatchEvent(new CustomEvent("player:step", { bubbles: true, detail: { step: n, name } }));
    }

    pause() {
      cancelAnimationFrame(this.frame);
      clearTimeout(this.timer);
      this.running = false;
      if (this.playing) this.playing.textContent = "Play";
    }

    play(again = false) {
      if (this.running && !again) { this.pause(); return; }
      this.pause();
      if (this.now >= this.lasts - LAST) this.seek(0);
      // A step that is over but for its last moment is done with: go on to the next one.
      if (this.steps[this.at()].to - this.now <= LAST * 1.5) this.seek(this.steps[this.at()].to);
      this.running = true;
      this.playing.textContent = "Pause";
      const speed = Number(this.querySelector("select").value);
      if (calm.matches) { this.cut(speed); return; }
      let last = performance.now();
      const next = (t) => {
        if (!this.running) return;
        const { to } = this.steps[this.at()], stops = this.querySelector("[type=checkbox]").checked;
        const now = this.now + Math.max(t - last, 0) / 1000 * speed;
        last = t;
        if (now >= to && (stops || to >= this.lasts)) { this.seek(to - LAST); this.pause(); return; }
        this.seek(now);
        this.frame = requestAnimationFrame(next);
      };
      this.frame = requestAnimationFrame(next);
    }

    cut(speed) {  // with less motion asked for: each step as it ends, for as long as it takes
      const n = this.at(), { from, to } = this.steps[n];
      this.seek(to - LAST);
      if (n === this.steps.length - 1 || this.querySelector("[type=checkbox]").checked) { this.pause(); return; }
      this.timer = setTimeout(() => { this.seek(to); this.cut(speed); }, (to - from) * 1000 / speed);
    }

    go(n) {  // while it plays, from the start of a step; otherwise to what the step comes to
      const step = this.steps[Math.min(Math.max(n, 0), this.steps.length - 1)];
      const playing = this.running;
      this.pause();
      this.seek(playing ? step.from : step.to - LAST);
      if (playing) this.play();
    }

    next() { this.go(this.at() + (this.running || this.now > 0 ? 1 : 0)); }
    back() { this.go(this.at() - 1); }
  }

  if (!customElements.get("ict-player")) customElements.define("ict-player", Player);
})();
