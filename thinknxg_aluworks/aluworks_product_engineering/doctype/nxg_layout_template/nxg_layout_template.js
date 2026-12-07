window.nxg_load_editor = window.nxg_load_editor || function () {
  if (window.NxgDrawingEditor) return Promise.resolve();
  if (!window.nxg_editor_promise) window.nxg_editor_promise = frappe.require("/assets/thinknxg_aluworks/js/nxg_drawing_editor.js");
  return window.nxg_editor_promise;
};

function nxg_lt_payload(frm) {
  return {
    template_name: frm.doc.template_name,
    columns: frm.doc.columns,
    rows: frm.doc.rows,
    frame_face_mm: frm.doc.frame_face_mm,
    mullion_face_mm: frm.doc.mullion_face_mm,
    panels: (frm.doc.panels || []).map((r) => ({ row_no: r.row_no, col_no: r.col_no, panel_type: r.panel_type })),
  };
}

function nxg_lt_apply(frm, st) {
  frm.doc.columns = st.columns;
  frm.doc.rows = st.rows;
  frm.clear_table("panels");
  (st.panels || []).forEach((p) => frm.add_child("panels", { row_no: p.row_no, col_no: p.col_no, panel_type: p.panel_type }));
  frm.refresh_field("columns");
  frm.refresh_field("rows");
  frm.refresh_field("panels");
  frm.dirty();
}

function nxg_lt_editor(frm) {
  const w = frm.fields_dict.preview_html && frm.fields_dict.preview_html.$wrapper;
  if (!w || !window.NxgDrawingEditor) return null;
  if (!frm.nxg_editor || !w[0].contains(frm.nxg_editor.wrapper)) {
    w.empty();
    const host = document.createElement("div");
    w[0].appendChild(host);
    const snapshot = () => { const p = nxg_lt_payload(frm); return { columns: p.columns, rows: p.rows, panels: p.panels }; };
    frm.nxg_editor = new window.NxgDrawingEditor({
      mode: "template",
      wrapper: host,
      emptyText: __("Set columns and rows, then fill the grid to see the drawing."),
      canEdit: () => !!(frm.perm && frm.perm[0] && frm.perm[0].write),
      snapshot,
      restore: (snap) => {
        nxg_lt_apply(frm, snap);
        return frappe.call({ method: "thinknxg_aluworks.api.configurator.preview_layout", args: { doc: nxg_lt_payload(frm) } }).then((r) => r.message);
      },
      edit: (op) =>
        frappe.call({ method: "thinknxg_aluworks.api.configurator.editor_template_edit", args: { doc: nxg_lt_payload(frm), op } }).then((r) => {
          const m = r.message || {};
          if (m.errors && m.errors.length) return { ok: false, errors: m.errors };
          nxg_lt_apply(frm, m);
          return { ok: true, preview: m.preview };
        }),
    });
  }
  return frm.nxg_editor;
}

frappe.ui.form.on("NXG Layout Template", {
  setup(frm) {
    frm.nxg_render = frappe.utils.debounce(() => frm.events.render_drawing(frm), 500);
  },
  refresh(frm) {
    window.nxg_load_editor().then(() => {
      if (frm.is_new() && !(frm.doc.panels || []).length) {
        frm.add_child("panels", { row_no: 1, col_no: 1, panel_type: "Fixed" });
        frm.refresh_field("panels");
      }
      frm.events.render_drawing(frm);
    });
  },
  render_drawing(frm) {
    const editor = nxg_lt_editor(frm);
    if (!editor) return;
    frappe.call({ method: "thinknxg_aluworks.api.configurator.preview_layout", args: { doc: nxg_lt_payload(frm) } })
      .then((r) => editor.render(r.message));
  },
  columns(frm) { frm.nxg_render(); },
  rows(frm) { frm.nxg_render(); },
  frame_face_mm(frm) { frm.nxg_render(); },
  mullion_face_mm(frm) { frm.nxg_render(); },
  panels_remove(frm) { frm.nxg_render(); },
});

frappe.ui.form.on("NXG Layout Panel", {
  row_no(frm) { frm.nxg_render(); },
  col_no(frm) { frm.nxg_render(); },
  panel_type(frm) { frm.nxg_render(); },
});
