window.nxg_load_editor = window.nxg_load_editor || function () {
  if (window.NxgDrawingEditor) return Promise.resolve();
  if (!window.nxg_editor_promise) window.nxg_editor_promise = frappe.require("/assets/thinknxg_aluworks/js/nxg_drawing_editor.js");
  return window.nxg_editor_promise;
};

function nxg_cfg_payload(frm) {
  const d = Object.assign({}, frm.doc);
  d.divisions = (frm.doc.divisions || []).map((r) => ({ axis: r.axis, index: r.index, size_mm: r.size_mm }));
  d.panel_overrides = (frm.doc.panel_overrides || []).map((r) => ({ row_no: r.row_no, col_no: r.col_no, panel_type: r.panel_type }));
  delete d.components;
  return d;
}

function nxg_cfg_editable(frm) {
  return !!window.NxgDrawingEditor && ["Draft", "Configured"].includes(frm.doc.status || "Draft") && !!(frm.perm && frm.perm[0] && frm.perm[0].write);
}

function nxg_cfg_snapshot(frm) {
  const p = nxg_cfg_payload(frm);
  return { divisions: p.divisions, panel_overrides: p.panel_overrides };
}

function nxg_cfg_apply(frm, snap) {
  frm.clear_table("divisions");
  (snap.divisions || []).forEach((d) => frm.add_child("divisions", { axis: d.axis, index: d.index, size_mm: d.size_mm }));
  frm.clear_table("panel_overrides");
  (snap.panel_overrides || []).forEach((o) => frm.add_child("panel_overrides", { row_no: o.row_no, col_no: o.col_no, panel_type: o.panel_type }));
  frm.refresh_field("divisions");
  frm.refresh_field("panel_overrides");
  frm.dirty();
}

function nxg_cfg_editor(frm) {
  const w = frm.fields_dict.preview_html && frm.fields_dict.preview_html.$wrapper;
  if (!w) return null;
  if (!frm.nxg_editor || !w[0].contains(frm.nxg_editor.wrapper)) {
    w.empty();
    const host = document.createElement("div");
    w[0].appendChild(host);
    frm.nxg_editor = new window.NxgDrawingEditor({
      mode: "configuration",
      wrapper: host,
      emptyText: __("Fill in system, series, layout and size to see the elevation."),
      canEdit: () => nxg_cfg_editable(frm),
      snapshot: () => nxg_cfg_snapshot(frm),
      restore: (snap) => {
        nxg_cfg_apply(frm, snap);
        return frappe.call({ method: "thinknxg_aluworks.api.configurator.preview_configuration", args: { doc: nxg_cfg_payload(frm) } }).then((r) => r.message);
      },
      edit: (op) =>
        frappe.call({ method: "thinknxg_aluworks.api.configurator.editor_config_edit", args: { doc: nxg_cfg_payload(frm), op } }).then((r) => {
          const m = r.message || {};
          if (m.errors && m.errors.length) return { ok: false, errors: m.errors };
          nxg_cfg_apply(frm, m);
          return { ok: true, preview: m.preview };
        }),
    });
  }
  return frm.nxg_editor;
}

function nxg_cfg_render(frm, res) {
  const w = frm.fields_dict.preview_html && frm.fields_dict.preview_html.$wrapper;
  if (!w) return;
  if (nxg_cfg_editable(frm)) {
    nxg_cfg_editor(frm).render(res);
    return;
  }
  frm.nxg_editor = null;
  let html = res.svg ? `<div style="text-align:center">${res.svg}</div>` : `<p class="text-muted">${__("Fill in system, series, layout and size to see the elevation.")}</p>`;
  if (res.errors && res.errors.length) html += `<div class="alert alert-danger" style="margin-top:8px">${res.errors.map(frappe.utils.escape_html).join("<br>")}</div>`;
  if (res.warnings && res.warnings.length) html += `<div class="alert alert-warning" style="margin-top:8px">${res.warnings.map(frappe.utils.escape_html).join("<br>")}</div>`;
  if (res.summary && res.summary.total_components != null) {
    html += `<p class="text-muted">${__("{0} components, {1} unresolved, {2} m of profile, {3} m2 of glass", [res.summary.total_components, res.summary.unresolved_count, res.summary.profile_length_m, res.summary.glass_area_sqm])}</p>`;
  }
  w.html(html);
}

frappe.ui.form.on("NXG Product Configuration", {
  setup(frm) {
    frm.nxg_preview = frappe.utils.debounce(() => frm.events.preview(frm), 600);
    frm.set_query("project_opening", () => ({ filters: { status: "Active" } }));
    frm.set_query("product_series", () => ({ filters: Object.assign({ disabled: 0 }, frm.doc.product_system ? { product_system: frm.doc.product_system } : {}) }));
    frm.set_query("layout_template", () => ({ filters: { disabled: 0, applicable_technology: ["in", ["All", frm.nxg_tech || "All"]] } }));
    frm.set_query("glass_specification", () => ({ filters: { disabled: 0 } }));
    frm.set_query("colour_finish", () => ({ filters: { applicable_to: ["in", ["All", frm.nxg_tech || "All"]] } }));
  },
  refresh(frm) {
    frm.events.load_technology(frm);
    window.nxg_load_editor().then(() => {
      if (frm.is_new() || nxg_cfg_editable(frm)) {
        frm.events.preview(frm);
        return;
      }
      frappe.call({ method: "thinknxg_aluworks.api.configurator.get_elevation_svg", args: { configuration: frm.doc.name } })
        .then((r) => nxg_cfg_render(frm, { svg: r.message, warnings: (frm.doc.warnings || "").split("\n").filter(Boolean), errors: [], summary: frm.doc }));
    });
    if (frm.is_new()) return;
    frm.add_custom_button(__("New Version"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.configurator.new_version", args: { configuration: frm.doc.name } }).then((r) => {
        frappe.model.sync(r.message);
        frappe.set_route("Form", r.message.doctype, r.message.name);
      }));
    frm.add_custom_button(__("Opening"), () => frappe.set_route("Form", "NXG Project Opening", frm.doc.project_opening), __("View"));
    if (["Approved", "Superseded"].includes(frm.doc.status)) frm.disable_save();
  },
  load_technology(frm) {
    if (!frm.doc.product_system) return;
    frappe.db.get_value("NXG Product System", frm.doc.product_system, "material_technology").then(({ message }) => {
      frm.nxg_tech = message && message.material_technology;
    });
  },
  project_opening(frm) {
    if (!frm.doc.project_opening) return;
    frappe.db.get_value("NXG Project Opening", frm.doc.project_opening, ["width_mm", "height_mm", "product_system", "product_series"]).then(({ message }) => {
      if (!message) return;
      frm.set_value({ width_mm: message.width_mm, height_mm: message.height_mm });
      if (message.product_system && !frm.doc.product_system) frm.set_value("product_system", message.product_system);
      if (message.product_series && !frm.doc.product_series) frm.set_value("product_series", message.product_series);
    });
  },
  product_system(frm) {
    frm.set_value("product_series", null);
    frm.events.load_technology(frm);
  },
  preview(frm) {
    if (!["Draft", "Configured"].includes(frm.doc.status || "Draft")) return;
    if (!(frm.doc.product_system && frm.doc.product_series && frm.doc.layout_template && frm.doc.width_mm && frm.doc.height_mm)) {
      nxg_cfg_render(frm, {});
      return;
    }
    frappe.call({ method: "thinknxg_aluworks.api.configurator.preview_configuration", args: { doc: nxg_cfg_payload(frm) } })
      .then((r) => nxg_cfg_render(frm, r.message));
  },
  product_series(frm) { frm.nxg_preview(); },
  layout_template(frm) {
    // Sizes and panel type changes belong to the grid they were made on.
    if ((frm.doc.divisions || []).length || (frm.doc.panel_overrides || []).length) {
      nxg_cfg_apply(frm, { divisions: [], panel_overrides: [] });
      if (frm.nxg_editor) { frm.nxg_editor.undoStack = []; frm.nxg_editor.redoStack = []; frm.nxg_editor.selected = null; }
      frappe.show_alert({ message: __("Panel sizes and panel type changes were cleared for the new layout."), indicator: "orange" });
    }
    frm.nxg_preview();
  },
  colour_finish(frm) { frm.nxg_preview(); },
  glass_specification(frm) { frm.nxg_preview(); },
  width_mm(frm) { frm.nxg_preview(); },
  height_mm(frm) { frm.nxg_preview(); },
  panel_overrides_remove(frm) { frm.nxg_preview(); },
});

// Add Row adds an extra component: the calculated rows are rebuilt on save, extra rows are kept as they are
function nxg_extra_row(frm, cdt, cdn) {
  // set the flag first, then redraw the row so the fields it unlocks (read_only_depends_on) become editable
  frappe.model.set_value(cdt, cdn, { is_extra: 1, element: "Extra", component_kind: "Accessory", qty: 1 }).then(() => {
    const grid = frm.fields_dict.components && frm.fields_dict.components.grid;
    const row = grid && grid.grid_rows_by_docname && grid.grid_rows_by_docname[cdn];
    if (row) { row.refresh(); }
  });
}
frappe.ui.form.on("NXG Product Configuration", { components_add: nxg_extra_row });

frappe.ui.form.on("NXG Configuration Division", {
  size_mm(frm) { frm.nxg_preview(); },
  divisions_remove(frm) { frm.nxg_preview(); },
});

frappe.ui.form.on("NXG Configuration Panel", {
  row_no(frm) { frm.nxg_preview(); },
  col_no(frm) { frm.nxg_preview(); },
  panel_type(frm) { frm.nxg_preview(); },
});

function nxg_tpl_html(rows) {
  if (!rows.length) return `<p class="text-muted">${__("No templates saved yet.")}</p>`;
  return `<div style="max-height:220px;overflow:auto">` + rows.map((t) =>
    `<div class="nxg-tpl-row" data-name="${frappe.utils.escape_html(t.name)}" style="padding:6px 8px;border-bottom:1px solid var(--border-color);cursor:pointer">
       <b>${frappe.utils.escape_html(t.name)}</b> <span class="text-muted">${frappe.utils.escape_html(t.product_system || "")} · ${frappe.utils.escape_html(t.layout_template || "")} · ${t.width_mm || ""} x ${t.height_mm || ""}</span>
       <div class="text-muted small">${frappe.utils.escape_html(t.description || "")}</div></div>`).join("") + `</div>`;
}

function nxg_tpl_load(frm, template) {
  return frappe.call({ method: "thinknxg_aluworks.api.configurator.get_template", args: { template: template, project_opening: frm.doc.project_opening }, freeze: true }).then((r) => {
    const res = r.message || {};
    if ((res.errors || []).length) { frappe.msgprint({ title: __("Template cannot be loaded"), message: res.errors.join("<br>"), indicator: "red" }); return; }
    Object.keys(res.values).forEach((k) => { frm.doc[k] = res.values[k]; frm.refresh_field(k); });
    frm.doc.from_template = template;
    frm.refresh_field("from_template");
    nxg_cfg_apply(frm, { divisions: res.divisions, panel_overrides: res.panel_overrides });
    frm.clear_table("components");
    (res.components || []).forEach((c) => frm.add_child("components", c));
    frm.refresh_field("components");
    frm.events.load_technology(frm);
    frm.dirty();
    frm.nxg_preview();
    frappe.show_alert({ message: __("Template {0} loaded. Change anything you need, then save.", [template]), indicator: "green" });
    if (res.changed_since_saved) frappe.msgprint({ title: __("Template has changed"), message: __("The masters or calculation rules have changed since this template was saved, so the components below differ from the saved ones. They are the ones that will be saved with this configuration."), indicator: "orange" });
  });
}

function nxg_tpl_payload(frm) {
  const d = nxg_cfg_payload(frm);
  return d;
}

function nxg_tpl_load_dialog(frm) {
  frappe.db.get_list("NXG Configuration Template", { filters: { disabled: 0 }, fields: ["name", "description", "product_system", "layout_template", "width_mm", "height_mm"], order_by: "modified desc", limit: 200 }).then((rows) => {
    const d = new frappe.ui.Dialog({
      title: __("Load Configuration Template"),
      fields: [
        { fieldname: "template", fieldtype: "Link", label: __("Template"), options: "NXG Configuration Template", reqd: 1, get_query: () => ({ filters: { disabled: 0 } }) },
        { fieldname: "list", fieldtype: "HTML" },
      ],
      primary_action_label: __("Load"),
      primary_action(v) {
        d.hide();
        const go = () => nxg_tpl_load(frm, v.template);
        if (frm.is_new() && !frm.doc.product_system) go();
        else frappe.confirm(__("This replaces the system, series, layout, finish, glass, size, panel sizes and components on this form. The template itself is not changed. Continue?"), go);
      },
    });
    d.fields_dict.list.$wrapper.html(nxg_tpl_html(rows));
    d.fields_dict.list.$wrapper.on("click", ".nxg-tpl-row", function () { d.set_value("template", this.dataset.name); });
    d.show();
  });
}

function nxg_tpl_save_dialog(frm, update) {
  const d = new frappe.ui.Dialog({
    title: update ? __("Update Template") : __("Save as New Template"),
    fields: update
      ? [{ fieldname: "template", fieldtype: "Link", label: __("Template to replace"), options: "NXG Configuration Template", reqd: 1, default: frm.doc.from_template },
         { fieldname: "description", fieldtype: "Small Text", label: __("Description"), description: __("Leave blank to keep the current description") }]
      : [{ fieldname: "template", fieldtype: "Data", label: __("Template Name"), reqd: 1 }, { fieldname: "description", fieldtype: "Small Text", label: __("Description") }],
    primary_action_label: update ? __("Update") : __("Save"),
    primary_action(v) {
      const run = () => frappe.call({
        method: "thinknxg_aluworks.api.configurator.save_template",
        args: { doc: nxg_tpl_payload(frm), template_name: v.template, description: v.description || null, update: update ? 1 : 0 }, freeze: true,
      }).then((r) => { d.hide(); frappe.show_alert({ message: __("Template {0} saved", [r.message]), indicator: "green" }); });
      if (update) frappe.confirm(__("Replace the saved template {0} with this configuration?", [v.template]), run); else run();
    },
  });
  d.show();
}

frappe.ui.form.on("NXG Product Configuration", {
  refresh(frm) {
    const editable = frm.is_new() || ["Draft", "Configured"].includes(frm.doc.status || "Draft");
    if (editable) frm.add_custom_button(__("Load Configuration Template"), () => nxg_tpl_load_dialog(frm), __("Template"));
    if (frm.doc.product_system && frm.doc.product_series && frm.doc.layout_template && frm.doc.width_mm && frm.doc.height_mm) {
      frm.add_custom_button(__("Save as New Template"), () => nxg_tpl_save_dialog(frm, false), __("Template"));
      frm.add_custom_button(__("Update Template"), () => nxg_tpl_save_dialog(frm, true), __("Template"));
    }
  },
});
