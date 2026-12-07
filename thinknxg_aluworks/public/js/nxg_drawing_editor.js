/* thinkNXG Aluworks - interactive drawing editor (Phase 3.1).

   Draws nothing itself: the server returns the SVG elevation and its geometry (mm). This script lays a transparent
   layer of hit areas over that drawing:
     - panel cells: click to select, drop a panel type from the palette (or click with a type "armed") to change it
     - dividers (mullions / transoms): drag, or focus and use the arrow keys, to resize the panels either side
     - layout templates only: add and remove columns and rows
   The editor only reports what the user did as an operation ({type: "move_divider", ...}); the server applies the
   rules (snap, minimum size, limits) and returns the new drawing. While dragging, the ghost line uses the same
   arithmetic as utils/editor.py so there is no visible jump when the server answers.
*/
(function (root) {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const DEFAULT_LIMITS = { snap_mm: 5, min_panel_mm: 100, max_columns: 8, max_rows: 6, panel_types: [] };
  const T = (s) => (typeof root.__ === "function" ? root.__(s) : s);

  // ------------------------------------------------------------------ pure helpers (mirrored in utils/editor.py)
  function round3(v) {
    return Math.round(v * 1000) / 1000;
  }

  function snap(value, step) {
    return step > 0 ? round3(Math.floor(value / step + 0.5) * step) : round3(value);
  }

  /* Move divider k (1-based, between panel k and k+1) by delta mm. Returns the new sizes or null. */
  function moveDivider(sizes, k, delta, step, minimum) {
    if (!(k >= 1 && k < sizes.length)) return null;
    const pair = sizes[k - 1] + sizes[k];
    if (pair < 2 * minimum) return null;
    let left = snap(sizes[k - 1] + delta, step);
    left = Math.min(Math.max(left, minimum), pair - minimum);
    const out = sizes.slice();
    out[k - 1] = round3(left);
    out[k] = round3(pair - left);
    return out;
  }

  // ------------------------------------------------------------------ DOM helpers
  function svgEl(name, attrs) {
    const n = document.createElementNS(NS, name);
    Object.keys(attrs || {}).forEach((k) => n.setAttribute(k, attrs[k]));
    return n;
  }

  function h(tag, attrs, text) {
    const n = document.createElement(tag);
    Object.keys(attrs || {}).forEach((k) => n.setAttribute(k, attrs[k]));
    if (text != null) n.textContent = text;
    return n;
  }

  function fmt(v) {
    return String(Math.round(v * 10) / 10);
  }

  function injectStyle() {
    if (document.getElementById("nxg-ed-style")) return;
    const s = document.createElement("style");
    s.id = "nxg-ed-style";
    s.textContent = [
      ".nxg-ed{outline:none}",
      ".nxg-ed-bar,.nxg-ed-sel{display:flex;flex-wrap:wrap;align-items:center;gap:4px;margin-bottom:6px}",
      ".nxg-ed-sel{padding:4px 6px;background:#f6eeee;border-left:3px solid #FF0000;font-size:12px}",
      ".nxg-ed-sel select{max-width:190px;height:26px;padding:0 4px}",
      ".nxg-ed-sep{width:1px;height:20px;background:#ccc;margin:0 4px}",
      ".nxg-chip{cursor:grab;border:1px solid #2A0C0F;background:#fff;color:#2A0C0F}",
      ".nxg-chip.active{background:#2A0C0F;color:#fff}",
      ".nxg-ed-stage{text-align:center;user-select:none;-webkit-user-select:none}",
      ".nxg-ed-stage svg{max-width:100%;height:auto}",
      ".nxg-hit{fill:#FF0000;fill-opacity:0;cursor:pointer}",
      ".nxg-hit:hover{fill-opacity:.07}",
      ".nxg-hit.nxg-drop{fill-opacity:.2}",
      ".nxg-hit.nxg-sel{fill-opacity:.12;stroke:#FF0000;stroke-width:2px;vector-effect:non-scaling-stroke}",
      ".nxg-handle{fill:#FF0000;fill-opacity:0;touch-action:none}",
      ".nxg-handle.nxg-v{cursor:ew-resize}.nxg-handle.nxg-h{cursor:ns-resize}",
      ".nxg-handle:hover,.nxg-handle:focus{fill-opacity:.28;outline:none}",
      ".nxg-ghost{stroke:#FF0000;stroke-dasharray:6 4;stroke-width:2px;vector-effect:non-scaling-stroke;pointer-events:none}",
      ".nxg-size{fill:#2A0C0F;font-family:sans-serif;pointer-events:none}",
      ".nxg-ed.nxg-busy{opacity:.65;pointer-events:none}",
    ].join("");
    document.head.appendChild(s);
  }

  // ------------------------------------------------------------------ the editor
  class NxgDrawingEditor {
    /* opts: mode ("configuration" | "template"), wrapper (HTMLElement), canEdit() -> bool,
             snapshot() -> plain object, restore(snapshot) -> Promise<preview>,
             edit(op) -> Promise<{ok, preview} | {ok:false, errors}>, emptyText */
    constructor(opts) {
      this.opts = opts;
      this.mode = opts.mode;
      this.wrapper = opts.wrapper;
      this.limits = DEFAULT_LIMITS;
      this.undoStack = [];
      this.redoStack = [];
      this.selected = null; // {row, col}
      this.brush = null; // armed panel type
      this.busy = false;
      this.notice = null;
      this.refocus = null;
      this.res = {};
      injectStyle();
      this.wrapper.addEventListener("keydown", (e) => this.onKey(e));
    }

    // ---------------------------------------------------------------- rendering
    render(res) {
      this.res = res || {};
      if (this.res.editor) this.limits = Object.assign({}, DEFAULT_LIMITS, this.res.editor);
      const geo = this.res.geometry;
      this.editable = !!(this.opts.canEdit() && (geo || this.mode === "template"));
      const w = this.wrapper;
      w.textContent = "";
      w.classList.add("nxg-ed");
      w.setAttribute("tabindex", "-1");
      if (this.editable) w.appendChild(this.buildBar());
      this.stage = h("div", { class: "nxg-ed-stage" });
      w.appendChild(this.stage);
      if (this.res.svg) {
        this.stage.innerHTML = this.res.svg; // produced by utils/elevation.py, which escapes every text value
        this.svg = this.stage.querySelector("svg");
        if (this.svg && geo && this.editable) this.buildOverlay(geo);
      } else {
        this.svg = null;
        this.stage.appendChild(h("p", { class: "text-muted" }, this.opts.emptyText || T("Nothing to draw yet.")));
      }
      if (this.editable && this.selected && geo) w.insertBefore(this.buildSelection(geo), this.stage);
      w.appendChild(this.buildMessages());
    }

    buildBar() {
      const bar = h("div", { class: "nxg-ed-bar" });
      (this.limits.panel_types || []).forEach((type) => {
        const chip = h("button", { type: "button", class: "btn btn-xs nxg-chip" + (this.brush === type ? " active" : ""), draggable: "true", title: T("Drag onto a panel, or click and then click panels") }, type);
        chip.addEventListener("dragstart", (e) => {
          e.dataTransfer.setData("text/plain", type);
          e.dataTransfer.effectAllowed = "copy";
        });
        chip.addEventListener("click", () => {
          this.brush = this.brush === type ? null : type;
          this.render(this.res);
        });
        bar.appendChild(chip);
      });
      bar.appendChild(h("span", { class: "nxg-ed-sep" }));
      bar.appendChild(this.button(T("Undo"), () => this.step(this.undoStack, this.redoStack), !this.undoStack.length));
      bar.appendChild(this.button(T("Redo"), () => this.step(this.redoStack, this.undoStack), !this.redoStack.length));
      bar.appendChild(h("span", { class: "nxg-ed-sep" }));
      if (this.mode === "configuration") {
        bar.appendChild(this.button(T("Equal widths"), () => this.commit({ type: "reset_axis", axis: "Column" })));
        bar.appendChild(this.button(T("Equal heights"), () => this.commit({ type: "reset_axis", axis: "Row" })));
        bar.appendChild(this.button(T("Reset all"), () => this.commit({ type: "reset_all" })));
      } else {
        const geo = this.res.geometry;
        bar.appendChild(this.button(T("Add column"), () => this.commit({ type: "add_column" })));
        bar.appendChild(this.button(T("Add row"), () => this.commit({ type: "add_row" })));
        bar.appendChild(this.button(T("Fill missing cells"), () => this.commit({ type: "complete" }), false));
        if (!geo) bar.title = T("The grid is incomplete; fill the missing cells to see the drawing.");
      }
      return bar;
    }

    button(label, onClick, disabled) {
      const b = h("button", { type: "button", class: "btn btn-xs btn-default" }, label);
      if (disabled) b.disabled = true;
      b.addEventListener("click", onClick);
      return b;
    }

    buildSelection(geo) {
      const cell = geo.panels.find((p) => p.row === this.selected.row && p.col === this.selected.col);
      const bar = h("div", { class: "nxg-ed-sel" });
      if (!cell) {
        this.selected = null;
        return bar;
      }
      bar.appendChild(h("b", {}, `P${cell.index}`));
      bar.appendChild(h("span", {}, `${T("row")} ${cell.row}, ${T("column")} ${cell.col} - ${fmt(cell.w)} x ${fmt(cell.h)} mm`));
      const select = h("select", { class: "form-control input-xs", "aria-label": T("Panel type") });
      (this.limits.panel_types || []).forEach((type) => {
        const o = h("option", { value: type }, type);
        if (type === cell.type) o.selected = true;
        select.appendChild(o);
      });
      select.addEventListener("change", () => this.commit({ type: "set_panel_type", row: cell.row, col: cell.col, panel_type: select.value }));
      bar.appendChild(select);
      if (this.mode === "configuration") {
        bar.appendChild(this.button(T("Back to layout type"), () => this.commit({ type: "reset_panel", row: cell.row, col: cell.col })));
      } else {
        bar.appendChild(this.button(T("Column right of this"), () => this.commit({ type: "add_column", after: cell.col })));
        bar.appendChild(this.button(T("Row below this"), () => this.commit({ type: "add_row", after: cell.row })));
        bar.appendChild(this.button(T("Remove this column"), () => this.commit({ type: "remove_column", index: cell.col }), geo.columns < 2));
        bar.appendChild(this.button(T("Remove this row"), () => this.commit({ type: "remove_row", index: cell.row }), geo.rows < 2));
      }
      return bar;
    }

    buildMessages() {
      const box = h("div", { "aria-live": "polite" });
      const add = (cls, lines) => {
        if (!lines || !lines.length) return;
        const d = h("div", { class: `alert ${cls}`, style: "margin-top:8px" });
        lines.forEach((line, i) => {
          if (i) d.appendChild(document.createElement("br"));
          d.appendChild(document.createTextNode(line));
        });
        box.appendChild(d);
      };
      add("alert-warning", this.notice && this.notice.length ? [T("Not applied:")].concat(this.notice) : null);
      add("alert-danger", this.res.errors);
      add("alert-warning", this.res.warnings);
      const s = this.res.summary;
      if (s && s.total_components != null) {
        box.appendChild(h("p", { class: "text-muted" },
          `${s.total_components} ${T("components")}, ${s.unresolved_count} ${T("unresolved")}, ${s.profile_length_m} m ${T("of profile")}, ${s.glass_area_sqm} m2 ${T("of glass")}`));
      }
      return box;
    }

    // ---------------------------------------------------------------- overlay
    pxPerMm() {
      const vb = this.svg.viewBox.baseVal;
      const width = parseFloat(this.svg.getAttribute("width")) || (this.svg.getBoundingClientRect().width);
      return vb && vb.width && width ? width / vb.width : 1;
    }

    buildOverlay(geo) {
      const svg = this.svg;
      const px = this.pxPerMm();
      const fs = Math.max(Math.max(geo.width, geo.height) / 40, 12);
      const pad = Math.max(geo.width, geo.height) * 0.09;
      const g = svgEl("g", { class: "nxg-overlay" });
      this.overlay = g;
      this.labels = { Column: [], Row: [] };

      if (this.mode === "configuration") {
        geo.col_widths.forEach((wd, i) => {
          const m = geo.panels.find((p) => p.col === i + 1);
          const t = svgEl("text", { class: "nxg-size", x: m.x + m.w / 2, y: -pad * 0.3, "font-size": fs, "text-anchor": "middle" });
          t.textContent = fmt(wd);
          g.appendChild(t);
          this.labels.Column.push(t);
        });
        geo.row_heights.forEach((ht, i) => {
          const m = geo.panels.find((p) => p.row === i + 1);
          const t = svgEl("text", { class: "nxg-size", x: geo.width + pad * 0.35, y: m.y + m.h / 2, "font-size": fs, "text-anchor": "middle", transform: `rotate(90 ${geo.width + pad * 0.35} ${m.y + m.h / 2})` });
          t.textContent = fmt(ht);
          g.appendChild(t);
          this.labels.Row.push(t);
        });
      }

      geo.panels.forEach((p) => {
        const r = svgEl("rect", { class: "nxg-hit", x: p.x, y: p.y, width: p.w, height: p.h, "data-row": p.row, "data-col": p.col });
        const title = svgEl("title");
        title.textContent = `P${p.index}: ${p.type}`;
        r.appendChild(title);
        if (this.selected && this.selected.row === p.row && this.selected.col === p.col) r.classList.add("nxg-sel");
        r.addEventListener("click", () => this.onCell(p));
        r.addEventListener("dragover", (e) => {
          e.preventDefault();
          r.classList.add("nxg-drop");
        });
        r.addEventListener("dragleave", () => r.classList.remove("nxg-drop"));
        r.addEventListener("drop", (e) => {
          e.preventDefault();
          r.classList.remove("nxg-drop");
          const type = e.dataTransfer.getData("text/plain");
          if ((this.limits.panel_types || []).includes(type)) this.commit({ type: "set_panel_type", row: p.row, col: p.col, panel_type: type });
        });
        g.appendChild(r);
      });

      if (this.mode === "configuration") {
        const hit = 18 / px;
        geo.mullions.forEach((m, i) => {
          const cx = m.x + m.w / 2;
          const size = Math.max(m.w, hit);
          this.addHandle(g, geo, "Column", i + 1, { x: cx - size / 2, y: m.y, width: size, height: m.h }, geo.col_widths);
        });
        geo.transoms.forEach((m, i) => {
          const cy = m.y + m.h / 2;
          const size = Math.max(m.h, hit);
          this.addHandle(g, geo, "Row", i + 1, { x: m.x, y: cy - size / 2, width: m.w, height: size }, geo.row_heights);
        });
      }
      svg.appendChild(g);
    }

    addHandle(g, geo, axis, k, box, sizes) {
      const vertical = axis === "Column";
      const r = svgEl("rect", Object.assign({
        class: `nxg-handle ${vertical ? "nxg-v" : "nxg-h"}`, tabindex: "0", role: "slider",
        "aria-label": `${vertical ? T("Column divider") : T("Row divider")} ${k}`,
        "aria-orientation": vertical ? "horizontal" : "vertical", "aria-valuenow": sizes[k - 1], "aria-valuemin": this.limits.min_panel_mm,
        "data-axis": axis, "data-k": k,
      }, box));
      const title = svgEl("title");
      title.textContent = T("Drag to resize, or use the arrow keys (Shift = 10 steps)");
      r.appendChild(title);
      r.addEventListener("pointerdown", (e) => this.startDrag(e, r, geo, axis, k));
      r.addEventListener("keydown", (e) => {
        const keys = vertical ? { ArrowLeft: -1, ArrowRight: 1 } : { ArrowUp: -1, ArrowDown: 1 };
        if (!(e.key in keys)) return;
        e.preventDefault();
        e.stopPropagation();
        this.refocus = { axis, k };
        this.commit({ type: "move_divider", axis, k, delta_mm: keys[e.key] * this.limits.snap_mm * (e.shiftKey ? 10 : 1) });
      });
      g.appendChild(r);
      if (this.refocus && this.refocus.axis === axis && this.refocus.k === k) {
        this.refocus = null;
        setTimeout(() => r.focus && r.focus(), 0);
      }
    }

    toMm(e) {
      const pt = this.svg.createSVGPoint();
      pt.x = e.clientX;
      pt.y = e.clientY;
      const p = pt.matrixTransform(this.svg.getScreenCTM().inverse());
      return { x: p.x, y: p.y };
    }

    startDrag(e, handle, geo, axis, k) {
      if (e.button !== undefined && e.button !== 0) return;
      e.preventDefault();
      const vertical = axis === "Column";
      const sizes = (vertical ? geo.col_widths : geo.row_heights).slice();
      const m = (vertical ? geo.mullions : geo.transoms)[k - 1];
      const start = this.toMm(e);
      const centre = vertical ? m.x + m.w / 2 : m.y + m.h / 2;
      const ghost = svgEl("line", Object.assign({ class: "nxg-ghost" }, vertical ? { x1: centre, x2: centre, y1: m.y, y2: m.y + m.h } : { y1: centre, y2: centre, x1: m.x, x2: m.x + m.w }));
      this.overlay.appendChild(ghost);
      const labels = this.labels[axis];
      let delta = 0;
      let next = sizes;
      if (handle.setPointerCapture) handle.setPointerCapture(e.pointerId);

      const paint = () => {
        const shift = next[k - 1] - sizes[k - 1];
        if (vertical) {
          ghost.setAttribute("x1", centre + shift);
          ghost.setAttribute("x2", centre + shift);
        } else {
          ghost.setAttribute("y1", centre + shift);
          ghost.setAttribute("y2", centre + shift);
        }
        if (labels[k - 1]) labels[k - 1].textContent = fmt(next[k - 1]);
        if (labels[k]) labels[k].textContent = fmt(next[k]);
      };
      const move = (ev) => {
        const p = this.toMm(ev);
        delta = vertical ? p.x - start.x : p.y - start.y;
        next = moveDivider(sizes, k, delta, this.limits.snap_mm, this.limits.min_panel_mm) || sizes;
        paint();
      };
      const finish = (cancel) => {
        handle.removeEventListener("pointermove", move);
        handle.removeEventListener("pointerup", up);
        handle.removeEventListener("pointercancel", abort);
        ghost.remove();
        if (cancel || Math.abs(next[k - 1] - sizes[k - 1]) < 0.001) {
          next = sizes;
          paint();
          return;
        }
        this.refocus = { axis, k };
        this.commit({ type: "move_divider", axis, k, delta_mm: delta });
      };
      const up = () => finish(false);
      const abort = () => finish(true);
      handle.addEventListener("pointermove", move);
      handle.addEventListener("pointerup", up);
      handle.addEventListener("pointercancel", abort);
    }

    onCell(p) {
      if (this.brush) {
        this.commit({ type: "set_panel_type", row: p.row, col: p.col, panel_type: this.brush });
        return;
      }
      this.selected = { row: p.row, col: p.col };
      this.render(this.res);
    }

    onKey(e) {
      if (!(e.ctrlKey || e.metaKey) || (e.key || "").toLowerCase() !== "z") {
        if (e.key === "Escape" && this.brush) {
          this.brush = null;
          this.render(this.res);
        }
        return;
      }
      e.preventDefault();
      if (e.shiftKey) this.step(this.redoStack, this.undoStack);
      else this.step(this.undoStack, this.redoStack);
    }

    // ---------------------------------------------------------------- operations
    setBusy(on) {
      this.busy = on;
      this.wrapper.classList.toggle("nxg-busy", on);
    }

    async commit(op) {
      if (this.busy || !this.editable) return;
      this.setBusy(true);
      try {
        const before = this.opts.snapshot();
        const out = await this.opts.edit(op);
        if (out && out.ok) {
          this.undoStack.push(before);
          if (this.undoStack.length > 50) this.undoStack.shift();
          this.redoStack = [];
          this.notice = null;
          this.setBusy(false);
          this.render(out.preview);
        } else {
          this.notice = (out && out.errors) || [];
          this.setBusy(false);
          this.render(this.res);
        }
      } finally {
        this.setBusy(false);
      }
    }

    async step(from, to) {
      if (this.busy || !from.length) return;
      this.setBusy(true);
      try {
        const current = this.opts.snapshot();
        const snap = from.pop();
        const preview = await this.opts.restore(snap);
        to.push(current);
        this.notice = null;
        this.setBusy(false);
        this.render(preview);
      } finally {
        this.setBusy(false);
      }
    }
  }

  NxgDrawingEditor.moveDivider = moveDivider;
  NxgDrawingEditor.snap = snap;
  root.NxgDrawingEditor = NxgDrawingEditor;
  if (typeof module !== "undefined" && module.exports) module.exports = NxgDrawingEditor;
})(typeof window !== "undefined" ? window : globalThis);
