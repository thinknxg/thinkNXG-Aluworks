frappe.ui.form.on("NXG Aluworks Settings", {
	refresh(frm) {
		const roles = ["System Manager", "thinkNXG Administrator"];
		if (!roles.some((r) => frappe.user.has_role(r))) return;
		frappe.call({ method: "thinknxg_aluworks.api.demo.demo_status" }).then((r) => {
			const s = r.message || {};
			if (s.state === "running") {
				frm.dashboard.set_headline(__("Loading demo data: {0}", [s.message]));
				return;
			}
			if (s.loaded) return;
			frm.add_custom_button(__("Load Demo Data"), () => {
				if (s.problem) {
					frappe.msgprint({ title: __("Demo data"), message: s.problem, indicator: "orange" });
					return;
				}
				frappe.confirm(
					__("Load the UAE demonstration dataset (ten projects, users, stock and accounting entries)? Use a demonstration site only. It runs in the background and takes a few minutes."),
					() => frappe.call({ method: "thinknxg_aluworks.api.demo.load_demo_data", freeze: true }).then(() => {
						frappe.show_alert({ message: __("Demo load started"), indicator: "green" });
						frm.reload_doc();
					})
				);
			}, __("Demo"));
		});
	},
	onload(frm) {
		frappe.realtime.off("nxg_demo_load");
		frappe.realtime.on("nxg_demo_load", (d) => {
			const done = d.state !== "running";
			frappe.show_alert({ message: d.message, indicator: d.state === "failed" ? "red" : done ? "green" : "blue" }, done ? 15 : 3);
			if (done) frm.reload_doc();
		});
	},
});
