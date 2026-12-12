const NXG_UNITS = { mm: 1, cm: 10, in: 25.4 };

function nxg_row_to_mm(frm, cdt, cdn) {
  const row = locals[cdt][cdn];
  const f = NXG_UNITS[row.unit || "mm"] || 1;
  frappe.model.set_value(cdt, cdn, "width_mm", Math.round((row.width || 0) * f * 1000) / 1000);
  frappe.model.set_value(cdt, cdn, "height_mm", Math.round((row.height || 0) * f * 1000) / 1000);
}

function nxg_totals(frm) {
  let qty = 0, area = 0;
  (frm.doc.measurements || []).forEach((r) => {
    qty += r.quantity || 0;
    area += ((r.width_mm || 0) * (r.height_mm || 0) / 1e6) * (r.quantity || 0);
  });
  frm.set_value("total_openings", qty);
  frm.set_value("total_area_sqm", Math.round(area * 100) / 100);
}

frappe.ui.form.on("NXG Site Survey", {
  setup(frm) {
    frm.set_query("enquiry", () => ({ filters: { status: ["not in", ["Won", "Lost"]] } }));
    frm.set_query("product_series", "measurements", (doc, cdt, cdn) => {
      const row = locals[cdt][cdn];
      return { filters: row.product_system ? { product_system: row.product_system, disabled: 0 } : { disabled: 0 } };
    });
  },
  refresh(frm) {
    if (frm.doc.docstatus === 1) {
      frm.add_custom_button(__("Project Openings"), () => frappe.set_route("List", "NXG Project Opening", { source_survey: frm.doc.name }));
      if (frappe.model.can_cancel(frm.doctype)) {
        frm.add_custom_button(__("Revise"), () =>
          frappe.confirm(
            __("To add or change measurements this survey is cancelled and a revised draft is opened. The project openings stay superseded until the revision is submitted. Continue?"),
            () => frappe.call({
              method: "thinknxg_aluworks.api.survey.revise_survey", args: { survey: frm.doc.name }, freeze: true,
              callback: (r) => r.message && frappe.set_route("Form", "NXG Site Survey", r.message),
            })
          ), __("Actions"));
        frm.dashboard.set_headline(__("Submitted measurements are locked. Use Actions > Revise to add or change openings."), "blue");
      }
    }
  },
});

frappe.ui.form.on("NXG Site Measurement", {
  width: nxg_row_to_mm, height: nxg_row_to_mm, unit: nxg_row_to_mm,
  width_mm(frm) { nxg_totals(frm); }, height_mm(frm) { nxg_totals(frm); }, quantity(frm) { nxg_totals(frm); },
  measurements_remove(frm) { nxg_totals(frm); },
  product_system(frm, cdt, cdn) { frappe.model.set_value(cdt, cdn, "product_series", null); },
});
