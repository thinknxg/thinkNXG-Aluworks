frappe.ui.form.on("NXG Aluworks Settings", {
	refresh(frm) {
		const roles = ["System Manager", "thinkNXG Administrator"];
		if (!roles.some((r) => frappe.user.has_role(r))) return;
		frm.events.nxg_poll_stop(frm);
		frappe.call({ method: "thinknxg_aluworks.api.demo.demo_status" }).then((r) => {
			const s = r.message || {};
			if (s.state === "running") {
				frm.events.nxg_counter(frm, s);
				frm.events.nxg_poll_start(frm);
				return;
			}
			if (s.state === "failed") frm.events.nxg_counter(frm, s);
			if (s.loaded) {
				frm.add_custom_button(__("Remove Demo Data"), () => {
					frappe.confirm(
						__("Remove the demonstration dataset? This cancels and deletes every document of Gulf Glass and Aluminium LLC (orders, invoices, payments, stock entries, production, installation and service records) and the demo users, customers, suppliers, items and product masters. It cannot be undone. It runs in the background."),
						() => frappe.call({ method: "thinknxg_aluworks.api.demo.remove_demo_data", freeze: true }).then(() => {
							frappe.show_alert({ message: __("Removal started"), indicator: "orange" });
							frm.reload_doc();
						})
					);
				}, __("Demo"));
				return;
			}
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
			frm.events.nxg_counter(frm, d);
			if (d.state !== "running") {
				frm.events.nxg_poll_stop(frm);
				if (d.state !== "failed") frm.reload_doc();
			}
		});
	},
	on_hide(frm) {
		frm.events.nxg_poll_stop(frm);
	},
	nxg_poll_start(frm) {
		frm.events.nxg_poll_stop(frm);
		// the live channel can drop on a slow site, so the counter also asks every few seconds
		frm._nxg_poll = setInterval(() => {
			frappe.call({ method: "thinknxg_aluworks.api.demo.demo_status", silent: true }).then((r) => {
				const s = r.message || {};
				frm.events.nxg_counter(frm, s);
				if (s.state !== "running") {
					frm.events.nxg_poll_stop(frm);
					frm.reload_doc();
				}
			});
		}, 4000);
	},
	nxg_poll_stop(frm) {
		if (frm._nxg_poll) clearInterval(frm._nxg_poll);
		frm._nxg_poll = null;
	},
	nxg_counter(frm, s) {
		const pct = Math.max(0, Math.min(100, Math.round(s.percent || 0)));
		const failed = s.state === "failed" || s.failed;
		const done = s.state === "done";
		const colour = failed ? "#c0392b" : done ? "#2e7d32" : "#FF0000";
		const mins = (sec) => (sec == null ? "" : sec >= 60 ? `${Math.floor(sec / 60)} min ${sec % 60} s` : `${sec} s`);
		const verb = s.removing ? __("Removing demo data") : __("Loading demo data");
		const title = failed ? __("Demo load stopped") : done ? __("Demo data loaded") : verb;
		const steps = s.total ? __("Step {0} of {1}", [Math.min((s.done || 0) + (done || failed ? 0 : 1), s.total), s.total]) : "";
		const what = [s.project ? `${frappe.utils.escape_html(s.project)}${s.project_name ? " · " + frappe.utils.escape_html(s.project_name) : ""}` : "", s.step ? frappe.utils.escape_html(s.step) : ""].filter(Boolean).join(" — ");
		const timing = [s.day ? __("Demo date {0}", [s.day]) : "", s.elapsed != null ? __("Elapsed {0}", [mins(s.elapsed)]) : "", s.eta != null && !failed && !done ? __("About {0} left", [mins(s.eta)]) : ""].filter(Boolean).join(" · ");
		const recent = (s.recent || []).slice().reverse().map((x, i) => `<div style="opacity:${1 - i * 0.1}">${i === 0 && !done && !failed ? "▶" : "✓"} ${frappe.utils.escape_html(x)}</div>`).join("");
		const html = `<div style="padding:10px 0;max-width:760px">
			<div style="display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:15px;color:${failed ? colour : "#2A0C0F"}">${title}</b><span style="font-size:22px;font-weight:700;color:${colour}">${pct}%</span></div>
			<div style="height:14px;background:#eee;border-radius:7px;overflow:hidden;margin:6px 0"><div style="height:100%;width:${pct}%;background:${colour};transition:width .4s"></div></div>
			<div style="display:flex;justify-content:space-between;font-size:12px;color:#555"><span>${steps}</span><span>${timing}</span></div>
			${what ? `<div style="margin-top:6px;font-size:13px"><b>${what}</b></div>` : ""}
			${failed ? `<div style="margin-top:6px;color:${colour};font-size:12px">${frappe.utils.escape_html(s.message || "")}<br>${s.removing ? __("Press Remove Demo Data to try again. The Error Log has the details.") : __("Remove the partial data, then load again. The Error Log has the full trace.")}</div>` : ""}
			${recent ? `<div style="margin-top:8px;font-size:11px;color:#777;line-height:1.5">${recent}</div>` : ""}
		</div>`;
		frm.dashboard.set_headline(html);
	},
});
