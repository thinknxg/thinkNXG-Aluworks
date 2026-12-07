frappe.ui.form.on("NXG Project Opening", {
  refresh(frm) {
    if (frm.is_new() || frm.doc.status !== "Active") return;
    frm.add_custom_button(__("Configure"), () =>
      frappe.new_doc("NXG Product Configuration", { project_opening: frm.doc.name }), __("Create"));
    frm.add_custom_button(__("Configurations"), () =>
      frappe.set_route("List", "NXG Product Configuration", { project_opening: frm.doc.name }), __("View"));
    if (frm.doc.active_configuration) {
      frm.add_custom_button(__("Approved Configuration"), () =>
        frappe.set_route("Form", "NXG Product Configuration", frm.doc.active_configuration), __("View"));
    }
  },
});

frappe.ui.form.on("NXG Project Opening", {
  refresh(frm) {
    if (frm.is_new()) return;
    frm.add_custom_button(__("Trace"), () =>
      frappe.call({ method: "thinknxg_aluworks.api.traceability.opening_trace", args: { opening: frm.doc.name }, freeze: true }).then((r) => {
        const t = r.message;
        const color = { Done: "green", Active: "blue", Failed: "red", Pending: "gray" };
        const rows = t.steps.map((s) => {
          const link = s.name ? `<a href="/app/${frappe.router.slug(s.doctype)}/${encodeURIComponent(s.name)}">${frappe.utils.escape_html(s.name)}</a>` : "";
          return `<tr><td>${frappe.utils.escape_html(__(s.label))}</td><td><span class="indicator-pill ${color[s.state]}">${__(s.state)}</span></td><td>${frappe.utils.escape_html(s.detail || "")}</td><td>${link}</td></tr>`;
        }).join("");
        frappe.msgprint({
          title: __("Opening {0}: {1}% complete", [t.opening_ref, t.progress]), wide: true,
          message: `<p>${__("Waiting at")}: <b>${frappe.utils.escape_html(__(t.waiting_at))}</b></p><table class="table table-bordered"><tbody>${rows}</tbody></table>`,
        });
      }), __("View"));
  },
});
