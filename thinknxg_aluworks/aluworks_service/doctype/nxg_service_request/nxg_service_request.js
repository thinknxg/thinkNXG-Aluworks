function nxg_r_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.aftersales.${method}`, args: Object.assign({ request: frm.doc.name }, args || {}), freeze: true }).then((r) => { frm.reload_doc(); return r; });
}

frappe.ui.form.on("NXG Service Request", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    const s = frm.doc.status;
    if (frm.doc.verdict && frm.doc.verdict !== "Not Checked") {
      frm.set_intro(`${__(frm.doc.verdict)}: ${frm.doc.verdict_note || ""}`, frm.doc.verdict === "In Warranty" ? "green" : "orange");
    }
    if (frm.is_dirty() || ["Closed", "Cancelled"].includes(s)) return;
    if (["Open", "Scheduled"].includes(s)) {
      frm.add_custom_button(__("Schedule Visit"), () => frappe.prompt([
        { fieldname: "visit_date", label: __("Visit Date"), fieldtype: "Date", reqd: 1, default: frappe.datetime.get_today() },
        { fieldname: "technician", label: __("Technician"), fieldtype: "Data" },
      ], (v) => nxg_r_call(frm, "schedule_visit", v), __("Schedule a visit"))).addClass("btn-primary");
    }
    if (["Open", "Scheduled"].includes(s)) frm.add_custom_button(__("Start Work"), () => nxg_r_call(frm, "set_service_status", { status: "In Progress" }), __("Actions"));
    if (["Open", "Scheduled", "In Progress"].includes(s)) {
      frm.add_custom_button(__("Resolve"), () => frappe.prompt({ fieldname: "resolution", label: __("Resolution"), fieldtype: "Small Text", reqd: 1, default: frm.doc.resolution }, (v) => nxg_r_call(frm, "set_service_status", { status: "Resolved", resolution: v.resolution }), __("Resolve request")));
      frm.add_custom_button(__("Cancel Request"), () => frappe.confirm(__("Cancel this request?"), () => nxg_r_call(frm, "set_service_status", { status: "Cancelled" })), __("Actions"));
    }
    if (s === "Resolved") {
      if (frm.doc.chargeable && flt(frm.doc.charge_amount) > 0 && !frm.doc.sales_invoice) {
        frm.add_custom_button(__("Create Sales Invoice"), () => nxg_r_call(frm, "create_service_invoice").then((r) => frappe.set_route("Form", "Sales Invoice", r.message))).addClass("btn-primary");
      }
      frm.add_custom_button(__("Close Request"), () => nxg_r_call(frm, "set_service_status", { status: "Closed" }), __("Actions"));
    }
    frm.add_custom_button(__("Warranty"), () => frappe.set_route("Form", "NXG Warranty", frm.doc.warranty), __("View"));
    if (frm.doc.sales_invoice) frm.add_custom_button(__("Sales Invoice"), () => frappe.set_route("Form", "Sales Invoice", frm.doc.sales_invoice), __("View"));
  },
});
