frappe.ui.form.on("NXG Configuration Template", {
  components_add(frm, cdt, cdn) {  // Add Row adds an extra component, kept as it is when the template is recalculated
    frappe.model.set_value(cdt, cdn, { is_extra: 1, element: "Extra", component_kind: "Accessory", qty: 1 }).then(() => {
      const row = frm.fields_dict.components.grid.grid_rows_by_docname[cdn];
      if (row) row.refresh();  // redraw so the fields it unlocks (read_only_depends_on) become editable
    });
  },
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("New Configuration"), () => {
      const d = new frappe.ui.Dialog({
        title: __("New Configuration from {0}", [frm.doc.name]),
        fields: [
          { fieldname: "project_opening", fieldtype: "Link", label: __("Project Opening"), options: "NXG Project Opening", reqd: 1 },
          { fieldname: "width_mm", fieldtype: "Float", label: __("Width (mm)"), default: frm.doc.width_mm },
          { fieldname: "height_mm", fieldtype: "Float", label: __("Height (mm)"), default: frm.doc.height_mm },
        ],
        primary_action_label: __("Create"),
        primary_action(v) {
          frappe.call({ method: "thinknxg_aluworks.api.configurator.new_configuration_from_template", args: { template: frm.doc.name, project_opening: v.project_opening, width_mm: v.width_mm, height_mm: v.height_mm }, freeze: true })
            .then((r) => { d.hide(); frappe.set_route("Form", "NXG Product Configuration", r.message); });
        },
      });
      d.show();
    });
    frm.add_custom_button(__("Duplicate"), () => frappe.prompt({ fieldname: "new_name", fieldtype: "Data", label: __("New Template Name"), reqd: 1 }, (v) =>
      frappe.call({ method: "thinknxg_aluworks.api.configurator.duplicate_template", args: { template: frm.doc.name, new_name: v.new_name } }).then((r) => frappe.set_route("Form", "NXG Configuration Template", r.message)),
      __("Duplicate Template"), __("Duplicate")), __("Manage"));
    frm.add_custom_button(__("Rename"), () => frappe.prompt({ fieldname: "new_name", fieldtype: "Data", label: __("New Name"), reqd: 1, default: frm.doc.name }, (v) =>
      frappe.call({ method: "thinknxg_aluworks.api.configurator.rename_template", args: { template: frm.doc.name, new_name: v.new_name } }).then((r) => frappe.set_route("Form", "NXG Configuration Template", r.message)),
      __("Rename Template"), __("Rename")), __("Manage"));
  },
});
