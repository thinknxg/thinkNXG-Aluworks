frappe.ui.form.on("NXG Configuration Template", {
  setup(frm) {
    const grid = frm.get_field("components").grid;  // components are calculated: only the quantity is typed, rows are not added or removed
    grid.cannot_add_rows = true;
    grid.cannot_delete_rows = true;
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
