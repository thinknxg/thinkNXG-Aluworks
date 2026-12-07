function nxg_s_call(frm, method, args) {
  return frappe.call({ method: `thinknxg_aluworks.api.delivery.${method}`, args: Object.assign({ snag: frm.doc.name }, args || {}), freeze: true }).then(() => frm.reload_doc());
}

frappe.ui.form.on("NXG Snag", {
  refresh(frm) {
    frm.set_intro("");
    if (frm.is_new()) return;
    if (frm.doc.status === "Closed") { frm.set_intro(__("Closed."), "green"); return; }
    if (frm.is_dirty()) return;
    if (frm.doc.status === "Open") {
      frm.set_intro(__("Open. Fix it, then the supervisor closes it."), "orange");
      frm.add_custom_button(__("Mark Fixed"), () => frappe.prompt({ fieldname: "resolution", label: __("How it was fixed"), fieldtype: "Small Text", reqd: 1 }, (v) => nxg_s_call(frm, "fix_snag", v), __("Fixed"))).addClass("btn-primary");
    } else {
      frm.set_intro(__("Fixed. Waiting for the supervisor to close it."), "blue");
      frm.add_custom_button(__("Close Snag"), () => nxg_s_call(frm, "close_snag")).addClass("btn-primary");
      frm.add_custom_button(__("Reopen"), () => nxg_s_call(frm, "reopen_snag"), __("Actions"));
    }
    frm.add_custom_button(__("Installation Job"), () => frappe.set_route("Form", "NXG Installation Job", frm.doc.installation_job), __("View"));
  },
});
