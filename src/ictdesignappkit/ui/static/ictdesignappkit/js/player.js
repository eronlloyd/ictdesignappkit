/* <ict-player>: controls for an animated drawing from the library, step by step. The page has the
 * drawing as an image and its steps as a list, which is all there is without this script. As an
 * element of its own it also starts when HTMX puts one on the page. */
(function () {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const NS = "http://www.w3.org/2000/svg";
  let made = 0;  // players on the page, to give each list of parts an id
  const words = (key) => key.replace(/[A-Z]/g, (m) => ` ${m.toLowerCase()}`).replace(/[_-]/g, " ");
  const titled = (el) => [...el.children].find((c) => c.localName === "title")?.textContent || "";
  const THIN = 1.5;  // pixels
  const MOST = 60;  // parts whose detail is kept at once
  const LISTED = 200;  // parts of one kind that are listed at once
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
      const asks = new Map([...this.querySelectorAll(".player-question")].map((q) => [q.dataset.step, q]));
      this.steps = [...this.querySelectorAll(".player-steps li")].map((item) => ({
        item, from: Number(item.dataset.from), to: Number(item.dataset.to), ask: asks.get(item.dataset.name),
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
      sheet.insertRule(".player-picked { fill: #1d4ed8; fill-opacity: 0.35; stroke: #1d4ed8; stroke-width: 3px; vector-effect: non-scaling-stroke; pointer-events: none; }", sheet.cssRules.length);
      root.adoptedStyleSheets = [sheet];
      root.append(document.adoptNode(drawn));
      this.moves = root.getAnimations();
      this.moves.forEach((a) => a.pause());
      this.controls.hidden = false;
      this.offer(root);
      this.look();
      this.outline(sheet);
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
      input.addEventListener("change", () => {  // typed to the end, or chosen from the list
        const el = input.value && this.named(input.value);
        if (!this.asked || !el) return;
        if (this.counts(el)) this.answer(el, true);
        else this.asked.querySelector(".player-verdict").textContent = `Pick a ${words(this.asked.dataset.among)}.`;
      });
      this.stage.addEventListener("click", (event) => {
        if (this.dragged) return;
        // What is under the pointer and can be seen now: a part that is yet to come is no answer.
        const under = root.elementsFromPoint(event.clientX, event.clientY).map((el) => el.closest("[data-id]"));
        // A question asks for a kind of part, which may hold the part clicked or lie under it.
        const held = (el) => { while (el && !this.counts(el)) el = el.parentElement?.closest("[data-id]"); return el; };
        const found = (this.asked ? under.map(held) : under).find((el) => el && this.seen(el)) || null;
        this.pick(found);
        if (this.asked && found) this.answer(found);
      });
      this.panel.hidden = false;
      const listed = this.querySelector(".player-list");
      listed.addEventListener("toggle", () => this.list());
      listed.hidden = false;
    }

    // --- every part that is there at this moment, in words, also those too small to be drawn from
    // this far: the same information without looking closer ---
    list() {
      const listed = this.querySelector(".player-list"), told = listed.querySelector("div");
      if (!listed.open || this.running) return;
      const kinds = new Map(), had = new Set();
      for (const el of this.root.querySelectorAll("[data-id]")) {
        const { id, kind = "part" } = el.dataset;
        if (had.has(id) || !this.there(el)) continue;
        had.add(id);
        if (!kinds.has(kind)) kinds.set(kind, []);
        kinds.get(kind).push(el);
      }
      const open = new Set([...told.querySelectorAll("details[open]")].map((d) => d.dataset.kind));
      const at = told.contains(document.activeElement) && document.activeElement.dataset.part;
      told.replaceChildren(...[...kinds].map(([kind, parts]) => {
        const group = document.createElement("details"), items = document.createElement("ul");
        group.dataset.kind = kind;
        group.open = open.has(kind);
        group.append(Object.assign(document.createElement("summary"), { textContent: `${words(kind)}: ${parts.length}` }), items);
        const fill = () => {
          if (!group.open || items.children.length) return;
          items.append(...parts.slice(0, LISTED).map((el) => {
            const item = document.createElement("li"), button = document.createElement("button");
            button.type = "button";
            button.dataset.part = el.dataset.id;
            button.textContent = titled(el) || el.dataset.id;
            button.addEventListener("click", () => this.pick(el));
            item.append(button);
            return item;
          }));
          if (parts.length > LISTED) items.append(Object.assign(document.createElement("li"), { textContent: `and ${parts.length - LISTED} more, to type by name` }));
        };
        group.addEventListener("toggle", fill);
        fill();
        return group;
      }));
      if (at) told.querySelector(`[data-part="${CSS.escape(at)}"]`)?.focus();
    }

    there(el) {  // at this moment of the animation, whatever the scale
      for (let up = el; up && up !== this.svg; up = up.parentElement) {
        const { opacity, visibility } = getComputedStyle(up);
        if (opacity === "0" || visibility === "hidden") return false;
      }
      return true;
    }

    mark(el, name) {  // a frame around a part, that moves and fades with it
      const box = el.getBBox(), mark = document.createElementNS(NS, "rect");
      for (const k of ["x", "y", "width", "height"]) mark.setAttribute(k, box[k]);
      mark.setAttribute("class", name);
      if (el.localName === "g") el.append(mark);
      else {
        if (el.hasAttribute("transform")) mark.setAttribute("transform", el.getAttribute("transform"));
        el.after(mark);
      }
      return mark;
    }

    // --- a question at the end of a step, answered by picking parts; the server checks it ---
    ask(form) {
      if (form === this.asked) return;
      this.picks?.forEach((p) => { p.mark.remove(); p.item.remove(); });
      this.picks = new Map();
      if (this.asked) this.asked.hidden = true;
      this.asked = form;
      if (!form) return;
      form.querySelector(".player-verdict").replaceChildren();
      form.querySelector("[type=submit]").disabled = true;
      form.hidden = false;
    }

    counts(el) { return !this.asked.dataset.among || el.dataset.kind === this.asked.dataset.among; }

    answer(el, typed = false) {  // pick a part, or take it back
      const { id } = el.dataset, had = this.picks.has(id);
      if (had && typed) return;
      const drop = (one) => { const p = this.picks.get(one); p.mark.remove(); p.item.remove(); this.picks.delete(one); };
      if (had) drop(id);
      else {
        if ("anyOne" in this.asked.dataset) [...this.picks.keys()].forEach(drop);
        const item = document.createElement("li"), off = document.createElement("button");
        off.type = "button";
        off.textContent = `${id} ×`;
        off.setAttribute("aria-label", `Take back ${id}`);
        off.addEventListener("click", () => { this.answer(el); this.querySelector("[name=part]").focus(); });
        item.append(off, Object.assign(document.createElement("input"), { type: "hidden", name: "part", value: id }));
        this.asked.querySelector(".player-picks").append(item);
        this.picks.set(id, { item, mark: this.mark(el, "player-picked") });
      }
      this.asked.querySelector(".player-verdict").replaceChildren();  // it was about another answer
      this.asked.querySelector("[type=submit]").disabled = !this.picks.size;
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

    // Outlines stay thin however close the view or the camera is: they grow to THIN pixels and no
    // more. A width that means something, such as a tray's, is a larger share of the drawing.
    outline(sheet) {
      if (!this.frame0) return;
      const widths = [...this.svg.querySelectorAll("[stroke-width]")].map((el) => el.getAttribute("stroke-width"));
      for (const w of new Set(widths)) {
        if (!(Number(w) > 0 && Number(w) <= this.frame0[2] / 800)) continue;
        sheet.insertRule(`[stroke-width="${w}"] { stroke-width: min(${w}px, max(${w}px / var(--close, 1), var(--thin, ${w}px))); }`, sheet.cssRules.length);
      }
      this.details = [...this.svg.querySelectorAll("[data-scales]")].map((el) => {
        const [from, to] = el.dataset.scales.split(" ").map(Number);
        return { el, from, to };
      });
      this.moved = this.svg.querySelector('[data-kind="camera"] > g > g') || this.svg;
      new ResizeObserver(() => this.thin()).observe(this.stage);
    }

    thin() {
      if (!this.moved) return;
      if (this.dataset.detail) {  // once the view has come to rest
        clearTimeout(this.rest);
        this.rest = setTimeout(() => this.fetchDetail(), 250);
      }
      // Pixels to a unit now, with the camera's part in it, and with the whole drawing in view
      const now = this.moved.getScreenCTM()?.a, whole = this.svg.getBoundingClientRect().width / this.frame0[2];
      if (!now || !whole || Math.abs(now / this.thinned - 1) < 0.05) return;  // too little to see
      this.thinned = now;
      this.svg.style.setProperty("--close", Math.max(now / whole, 1));
      this.svg.style.setProperty("--thin", `${THIN / now}px`);
      // Detail that belongs at this scale: its range is in units of the drawing to a millimeter on
      // paper, at CSS's 96 pixels to an inch. A little wider, so ranges that meet leave no gap.
      const paper = 96 / 25.4 / now;
      this.details.forEach(({ el, from, to }) => {
        el.style.display = paper >= from * 0.98 && paper <= to * 1.02 ? "" : "none";
      });
    }

    // --- what is inside the parts in view, fetched when the view is close enough to see it ---
    async fetchDetail() {
      if (this.running || !this.isConnected) return;
      const { detail, detailKind, detailScale } = this.dataset;
      this.inside ??= new Map();  // a part's id to the group with its detail, newest last
      const near = 96 / 25.4 / this.moved.getScreenCTM()?.a <= Number(detailScale) * 1.02;
      for (const g of this.inside.values()) if (g) g.style.display = near ? "" : "none";
      if (!near) return;
      const view = this.stage.getBoundingClientRect(), mid = [view.x + view.width / 2, view.y + view.height / 2];
      const parts = new Map();  // by id, each once: a part's label can be a group of its own, after it
      for (const el of this.svg.querySelectorAll(`g[data-id][data-kind="${CSS.escape(detailKind)}"]`)) {
        if (!parts.has(el.dataset.id) && this.seen(el)) parts.set(el.dataset.id, el);
      }
      const wanted = [...parts.values()]
        .map((el) => ({ el, box: el.getBoundingClientRect() }))
        .filter(({ box }) => box.right > view.left && box.left < view.right && box.bottom > view.top && box.top < view.bottom)
        .map(({ el, box }) => ({ el, far: Math.hypot(box.x + box.width / 2 - mid[0], box.y + box.height / 2 - mid[1]) }))
        .sort((a, b) => a.far - b.far).slice(0, MOST);
      await Promise.all(wanted.map(({ el }) => this.fill(el, detail)));
      const now = new Set(wanted.map(({ el }) => el.dataset.id));
      for (const [id, g] of this.inside) {
        if (this.inside.size <= MOST) break;
        if (!now.has(id)) { g?.remove(); this.inside.delete(id); }
      }
    }

    async fill(el, address) {
      const { id } = el.dataset;
      if (this.inside.has(id)) return;
      this.inside.set(id, null);  // asked for
      const url = new URL(address, document.baseURI);
      url.searchParams.set("part", id);
      const answer = await fetch(url).catch(() => null);
      if (!answer || !answer.ok) { this.inside.delete(id); return; }
      if (answer.status === 204) return;  // there is nothing inside
      const drawn = new DOMParser().parseFromString(await answer.text(), "image/svg+xml").documentElement;
      if (drawn.localName !== "svg" || !this.inside.has(id)) return;
      const g = document.createElementNS(NS, "g");
      drawn.querySelectorAll("style").forEach((s) => s.remove());
      g.append(...[...drawn.childNodes].map((n) => document.adoptNode(n)));
      const over = el.querySelector(":scope > .player-mark, :scope > .player-picked");
      el.insertBefore(g, over);
      this.inside.set(id, g);
    }

    // What is inside a part that was picked, in words, however far away the view is.
    async tellInside(el, told) {
      this.inside ??= new Map();
      await this.fill(el, this.dataset.detail);
      const g = this.inside.get(el.dataset.id);
      if (!g) return;
      if (96 / 25.4 / this.moved.getScreenCTM()?.a > Number(this.dataset.detailScale) * 1.02) g.style.display = "none";
      if (!this.root.querySelector(".player-mark") || this.picked !== el) return;  // another was picked meanwhile
      const names = [...new Set([...g.querySelectorAll("[data-id]")].map((one) => titled(one) || one.dataset.id))];
      if (!names.length) return;
      const more = names.length > LISTED ? ` and ${names.length - LISTED} more` : "";
      told.append(Object.assign(document.createElement("p"), { textContent: `Inside: ${names.slice(0, LISTED).join(", ")}${more}.` }));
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
      this.thin();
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
      if (!box.width && !box.height) return null;  // hidden at this scale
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
      this.picked = el;
      const { id, kind = "", ifcGuid, ...data } = el.dataset;
      const title = titled(el);
      const rows = Object.entries({ ...(title && { name: title }), ...(kind && { kind: words(kind) }), ...data });
      const list = document.createElement("dl");
      for (const [key, value] of rows) {
        const row = document.createElement("div");
        row.append(Object.assign(document.createElement("dt"), { textContent: words(key) }),
          Object.assign(document.createElement("dd"), { textContent: value }));
        list.append(row);
      }
      told.append(list);
      if (this.dataset.detail && kind === this.dataset.detailKind) this.tellInside(el, told);
      this.mark(el, "player-mark");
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
      this.thin();
      this.slider.value = this.now;
      const n = this.at(), { to: ends, ask } = this.steps[n];
      if (!this.running) this.list();
      this.ask(ask && this.now >= ends - LAST * 1.5 ? ask : null);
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
      const ran = this.running;
      this.running = false;
      if (ran && this.root) this.list();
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
        const { to, ask } = this.steps[this.at()], stops = ask || this.querySelector("[type=checkbox]").checked;
        const now = this.now + Math.max(t - last, 0) / 1000 * speed;
        last = t;
        if (now >= to && (stops || to >= this.lasts)) { this.seek(to - LAST); this.pause(); return; }
        this.seek(now);
        this.frame = requestAnimationFrame(next);
      };
      this.frame = requestAnimationFrame(next);
    }

    cut(speed) {  // with less motion asked for: each step as it ends, for as long as it takes
      const n = this.at(), { from, to, ask } = this.steps[n];
      this.seek(to - LAST);
      if (ask || n === this.steps.length - 1 || this.querySelector("[type=checkbox]").checked) { this.pause(); return; }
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
