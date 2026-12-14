function nxg_est_sheet_defaults(frm) {
  if (!frm.doc.cost_sheet) return Promise.resolve();
  return Promise.all([
    frappe.db.get_value("NXG Cost Sheet", frm.doc.cost_sheet, ["overhead_percent", "margin_percent", "contingency_percent"]),
    frappe.call({ method: "thinknxg_aluworks.api.estimation.fetch_conversion_rate", args: { cost_sheet: frm.doc.cost_sheet, estimate_date: frm.doc.estimate_date } }),
  ]).then(([vals, rate]) => {
    const v = vals.message || {};
    frm.set_value("overhead_percent", v.overhead_percent || 0);
    frm.set_value("margin_percent", v.margin_percent || 0);
    frm.set_value("contingency_percent", v.contingency_percent || 0);
    const r = rate.message || {};
    if (r.rate) frm.set_value("conversion_rate", r.rate);
    else frappe.show_alert({ message: __("No exchange rate from {0} to {1}. Enter the conversion rate yourself or add a Currency Exchange record.", [r.from_currency, r.to_currency]), indicator: "orange" });
  });
}

function nxg_est_row_amounts(row) {
  row.labour_rate = flt(row.labour_quantity) * flt(row.labour_per_opening);
  row.transport_amount = flt(row.transport_quantity) * flt(row.transport_per_opening);
}

function nxg_est_shared_changed(frm, field) {
  // the shared rate changed: openings that follow it (not typed for the opening, and still at the old shared rate) follow it now; the server does the same on save
  const old = (frm.__shared_rates || {})[field];
  (frm.doc.opening_rates || []).forEach((row) => {
    if (row.project_opening && !row.individual && flt(row[field]) === flt(old)) {
      row[field] = frm.doc[field];
      nxg_est_row_amounts(row);
    }
  });
  frm.__shared_rates = Object.assign({}, frm.__shared_rates, { [field]: frm.doc[field] });
  frm.refresh_field("opening_rates");
}

function nxg_est_opening_rates(frm) {
  frm.__shared_rates = { labour_per_opening: frm.doc.labour_per_opening, transport_per_opening: frm.doc.transport_per_opening };
  const grid = frm.get_field("opening_rates").grid;
  grid.cannot_add_rows = true;
  grid.wrapper.find(".grid-add-row").hide();
  if (frm.is_new() || frm.doc.status !== "Draft" && frm.doc.status !== "Costed") return;
  if (grid.__apply_button) return;
  grid.__apply_button = grid.add_custom_button(__("Apply Rates"), () => nxg_est_apply_rates(frm));
}

function nxg_est_apply_rates(frm) {
  const run = () => {
    const rows = frm.doc.opening_rates || [];
    const picked = grid_selected(frm);
    const series = [...new Set(rows.filter((r) => r.project_opening && r.opening_series).map((r) => r.opening_series))];
    const d = new frappe.ui.Dialog({
      title: __("Apply Rates to Openings"),
      fields: [
        { fieldname: "scope", label: __("Apply To"), fieldtype: "Select", reqd: 1, default: picked.length ? "Selected Openings" : "All Openings",
          options: ["All Openings", "Series", "Selected Openings"].join("\n") },
        { fieldname: "opening_series", label: __("Series"), fieldtype: "Select", options: ["", ...series].join("\n"), depends_on: "eval:doc.scope=='Series'", mandatory_depends_on: "eval:doc.scope=='Series'" },
        { fieldname: "selected", label: __("Selected Openings"), fieldtype: "HTML", depends_on: "eval:doc.scope=='Selected Openings'",
          options: `<div class="text-muted small">${picked.length ? picked.map((r) => frappe.utils.escape_html(r.opening_ref || r.project_opening)).join(", ") : __("Tick the rows in the Opening Rates table first.")}</div>` },
        { fieldtype: "Section Break", label: __("Leave empty what should stay as it is") },
        { fieldname: "labour_quantity", label: __("Labour Quantity"), fieldtype: "Float" },
        { fieldname: "labour_per_opening", label: __("Labour per Opening"), fieldtype: "Currency", options: "cost_sheet_currency" },
        { fieldtype: "Column Break" },
        { fieldname: "transport_quantity", label: __("Transport Quantity"), fieldtype: "Float" },
        { fieldname: "transport_per_opening", label: __("Transport per Opening"), fieldtype: "Currency", options: "cost_sheet_currency" },
        { fieldtype: "Section Break" },
        { fieldname: "overwrite", label: __("Overwrite openings with their own rates"), fieldtype: "Check",
          description: __("Openings whose rates were typed for them are skipped unless this is ticked.") },
      ],
      primary_action_label: __("Apply"),
      primary_action(v) {
        const args = { scope: v.scope, opening_series: v.opening_series, overwrite: v.overwrite ? 1 : 0,
          openings: JSON.stringify(picked.map((r) => r.project_opening)) };
        ["labour_quantity", "labour_per_opening", "transport_quantity", "transport_per_opening"].forEach((k) => { if (v[k] !== undefined && v[k] !== null && v[k] !== "") args[k] = v[k]; });
        frm.call({ doc: frm.doc, method: "apply_shared_rates", args }).then((r) => {
          d.hide();
          const m = r.message || {};
          frappe.show_alert({ message: __("Applied to {0} openings. {1} with their own rates were left as they are.", [m.applied, m.skipped]), indicator: "green" });
          frm.reload_doc();
        });
      },
    });
    d.show();
  };
  if (frm.is_dirty()) frm.save().then(run); else run();
}

function grid_selected(frm) {
  return frm.get_field("opening_rates").grid.get_selected_children().filter((r) => r.project_opening);
}

function nxg_est_summary(frm) {
  frm.dashboard.clear_headline();
  if (frm.is_new() || !frm.doc.total_selling) return;
  frappe.call({ method: "thinknxg_aluworks.api.estimation.estimate_summary", args: { estimate: frm.doc.name } }).then((r) => {
    const s = r.message;
    if (!s) return;
    const fmt = (v) => format_currency(v, s.currency);
    frm.dashboard.set_headline(__("{0} openings, {1} units, {2} m2. Selling {3}, tax {4}%, grand total {5}.", [s.openings, s.units, s.area_sqm, fmt(s.total_selling), s.tax_percent, fmt(s.grand_total)]));
    const bars = s.breakdown.filter((b) => b.amount > 0);
    const colours = ["var(--primary)", "var(--blue-500)", "var(--green-500)", "var(--orange-500)", "var(--cyan-500)", "var(--yellow-500)", "var(--gray-600)", "var(--red-500)"];
    const html = `<div class="nxg-split" style="display:flex;height:14px;border-radius:7px;overflow:hidden;margin:8px 0">${bars.map((b, i) =>
      `<div title="${frappe.utils.escape_html(b.category)} ${b.percent}%" style="width:${b.percent}%;background:${colours[i % colours.length]}"></div>`).join("")}</div>
      <div class="text-muted small" style="display:flex;flex-wrap:wrap;gap:4px 16px">${bars.map((b, i) =>
      `<span><span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${colours[i % colours.length]};margin-right:4px"></span>${frappe.utils.escape_html(__(b.category))} ${fmt(b.amount)} (${b.percent}%)</span>`).join("")}</div>`;
    frm.dashboard.add_section(html, __("Cost Breakdown"));
  });
}

const NXG_ELEV = { pop: null, timer: null, bound: false };

function nxg_elev_hide() {
  clearTimeout(NXG_ELEV.timer);
  if (NXG_ELEV.pop) {
    NXG_ELEV.pop.remove();
    NXG_ELEV.pop = null;
  }
}

function nxg_elev_show($thumb, svg) {
  nxg_elev_hide();
  const $pop = $(`<div class="nxg-elev-pop" style="position:fixed;z-index:1100;background:#fff;border:1px solid var(--border-color);border-radius:8px;box-shadow:var(--shadow-lg);padding:8px;line-height:0;max-width:340px;max-height:340px"></div>`).appendTo(document.body);
  $pop.html(svg).find("svg").css({ maxWidth: "320px", maxHeight: "320px", display: "block" });
  const t = $thumb[0].getBoundingClientRect(), p = $pop[0].getBoundingClientRect();
  let left = t.right + 8;
  if (left + p.width > window.innerWidth - 8) left = Math.max(8, t.left - p.width - 8);
  const top = Math.min(Math.max(8, t.top + t.height / 2 - p.height / 2), Math.max(8, window.innerHeight - p.height - 8));
  $pop.css({ left: left + "px", top: top + "px" });
  $pop.on("mouseenter", () => clearTimeout(NXG_ELEV.timer)).on("mouseleave", nxg_elev_hide);
  NXG_ELEV.pop = $pop;
}

function nxg_elev_fill(frm) {
  const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
  if (!grid) return;
  const drawings = (frm.doc.__onload || {}).elevations || {};
  grid.wrapper.find('.grid-row .col[data-fieldname="elevation_diagram"] .static-area').each(function () {
    const $cell = $(this);
    const name = $cell.closest(".grid-row").attr("data-name");
    const row = name && locals["NXG Estimate Opening"] && locals["NXG Estimate Opening"][name];
    const svg = row && row.configuration && drawings[row.configuration];
    if (!svg) {
      if ($cell.children(".nxg-elev-thumb").length) $cell.empty();
      return;
    }
    if ($cell.children(".nxg-elev-thumb").data("cfg") === row.configuration) return;
    $cell.html(`<span class="nxg-elev-thumb" style="display:inline-block;width:32px;height:32px;line-height:0;cursor:zoom-in;vertical-align:middle"></span>`);
    const $t = $cell.children(".nxg-elev-thumb").data("cfg", row.configuration).html(svg);
    $t.find("svg").css({ width: "32px", height: "32px", display: "block" });
  });
}

function nxg_elev_setup(frm) {
  nxg_elev_fill(frm);
  const grid = frm.fields_dict.items && frm.fields_dict.items.grid;
  if (!grid) return;
  if (frm.nxg_elev_observer) frm.nxg_elev_observer.disconnect();
  frm.nxg_elev_observer = new MutationObserver(() => {
    if (frm.nxg_elev_busy) return;
    frm.nxg_elev_busy = true;
    nxg_elev_fill(frm);
    frm.nxg_elev_busy = false;
  });
  frm.nxg_elev_observer.observe(grid.wrapper[0], { childList: true, subtree: true });
  grid.wrapper.off("mouseenter.nxgelev mouseleave.nxgelev")
    .on("mouseenter.nxgelev", ".nxg-elev-thumb", function () {
      const $t = $(this), svg = ((frm.doc.__onload || {}).elevations || {})[$t.data("cfg")];
      if (svg) nxg_elev_show($t, svg);
    })
    .on("mouseleave.nxgelev", ".nxg-elev-thumb", () => {
      clearTimeout(NXG_ELEV.timer);
      NXG_ELEV.timer = setTimeout(nxg_elev_hide, 150);
    });
  if (!NXG_ELEV.bound) {
    NXG_ELEV.bound = true;
    window.addEventListener("scroll", nxg_elev_hide, true);
    if (frappe.router && frappe.router.on) frappe.router.on("change", nxg_elev_hide);
  }
}


function nxg_mat_heads(frm) {
  const grid = frm.fields_dict.materials && frm.fields_dict.materials.grid;
  if (!grid) return;
  const $rows = grid.wrapper.find(".grid-body .rows");
  if (!$rows.length) return;
  const wanted = [];
  let last = null;
  $rows.children(".grid-row").each(function () {
    const name = $(this).attr("data-name");
    const row = name && locals["NXG Estimate Material"] && locals["NXG Estimate Material"][name];
    if (!row) return;
    const title = row.configuration_title || "";
    const key = title + "\u0001" + (row.opening_series || "");
    if (last === null || key !== last) wanted.push([this, title, row.opening_series || ""]);
    last = key;
  });
  const have = $rows.children(".nxg-mat-head").map(function () { return $(this).data("title") + "|" + $(this).data("series") + "|" + ($(this).next().attr("data-name") || ""); }).get().join(",");
  const need = wanted.map(([el, t, sr]) => t + "|" + sr + "|" + $(el).attr("data-name")).join(",");
  if (have === need) return;
  $rows.children(".nxg-mat-head").remove();
  wanted.forEach(([el, title, series]) => {
    $(`<div class="nxg-mat-head" style="padding:6px 12px;background:var(--bg-gray, #f3f3f3);font-weight:600;border-bottom:1px solid var(--border-color, #d1d8dd)"></div>`)
      .text((title || __("Materials without a configuration")) + (title && series ? " (" + series + ")" : "")).data("title", title).data("series", series).insertBefore(el);
  });
}

function nxg_mat_setup(frm) {
  const grid = frm.fields_dict.materials && frm.fields_dict.materials.grid;
  if (!grid) return;
  nxg_mat_heads(frm);
  if (frm.nxg_mat_observer) frm.nxg_mat_observer.disconnect();
  frm.nxg_mat_observer = new MutationObserver(() => nxg_mat_heads(frm));
  frm.nxg_mat_observer.observe(grid.wrapper[0], { childList: true, subtree: true });
}

frappe.ui.form.on("NXG Estimate", {
  before_workflow_action(frm) { return nxg_wf_reason(frm, { Reject: { field: "rejection_reason", label: "Why is the estimate rejected?" } }); },
  refresh(frm) {
    nxg_elev_setup(frm);
    nxg_mat_setup(frm);
    const locked = ["Submitted", "Approved", "Rejected", "Superseded"].includes(frm.doc.status);
    frm.set_intro("");
    if (!frm.is_new()) {
      if (frm.doc.status === "Submitted") frm.set_intro(__("This estimate is waiting for approval and is locked."), "blue");
      else if (frm.doc.status === "Rejected") frm.set_intro(__("Rejected: {0}. Use New Version to revise it.", [frm.doc.rejection_reason || ""]), "red");
      else if (locked) frm.set_intro(__("This estimate is {0} and locked. Use New Version to change it.", [frm.doc.status.toLowerCase()]), "blue");
      else if (frm.doc.unpriced_count) frm.set_intro(__("{0} lines have no rate, so this estimate stays in Draft and cannot be approved. See the warnings below.", [frm.doc.unpriced_count]), "orange");
      else if (frm.doc.status === "Costed") frm.set_intro(__("Every line is priced. Review the totals, then submit it for approval."), "green");
      if (frm.doc.status === "Approved" && !frm.is_dirty() && frappe.model.can_create("NXG Quotation")) {
        const open_quotation = (another) => frappe.call({
          method: "thinknxg_aluworks.api.quotation.create_quotation_from_estimate", args: { estimate: frm.doc.name, another: another ? 1 : 0 }, freeze: true,
        }).then((r) => {
          const out = r.message || {};
          if (out.existing) {
            const list = out.existing.map((q) => `${q.name} (${q.status})`).join(", ");
            frappe.confirm(__("This estimate already has {0}. Create another quotation anyway?", [list]), () => open_quotation(true));
          } else if (out.values) {
            frappe.new_doc("NXG Quotation", out.values);
          }
        });
        frm.add_custom_button(__("Create Quotation"), () => open_quotation(false)).addClass("btn-primary");
        frm.add_custom_button(__("Quotations"), () => frappe.set_route("List", "NXG Quotation", { estimate: frm.doc.name }), __("View"));
      }
      frm.add_custom_button(__("New Version"), () => frappe.prompt([{ fieldname: "reason", label: __("Reason for the new version"), fieldtype: "Small Text" }],
        (v) => frappe.call({ method: "thinknxg_aluworks.api.estimation.new_version", args: { estimate: frm.doc.name, reason: v.reason } })
          .then((r) => { frappe.model.sync(r.message); frappe.set_route("Form", "NXG Estimate", r.message.name); }), __("New Version"), __("Create")), __("Actions"));
      if (frm.doc.revision_of) frm.add_custom_button(__("Compare with Version it Replaces"), () => frappe.set_route("query-report", "NXG Estimate Revision Comparison", { old: frm.doc.revision_of, new: frm.doc.name }), __("View"));
      frm.add_custom_button(__("Enquiry"), () => frappe.set_route("Form", "NXG Enquiry", frm.doc.enquiry), __("View"));
      frm.add_custom_button(__("Bill of Materials"), () => frappe.set_route("query-report", "NXG Estimate Bill of Materials", { estimate: frm.doc.name }), __("View"));
      frm.add_custom_button(__("Cost Breakdown"), () => frappe.set_route("query-report", "NXG Estimate Cost Breakdown", { estimate: frm.doc.name }), __("View"));
      frm.add_custom_button(__("Section Summary"), () => frappe.set_route("query-report", "NXG Estimate Section Summary", { estimate: frm.doc.name }), __("View"));
      frm.add_custom_button(__("Detailed Cost Sheet"), () => frappe.set_route("query-report", "NXG Estimate Cost Sheet Lines", { estimate: frm.doc.name }), __("View"));
      nxg_est_summary(frm);
    }
    nxg_est_opening_rates(frm);
    frm.toggle_enable(["cost_sheet", "estimate_date", "conversion_rate", "overhead_percent", "margin_percent", "contingency_percent", "contingency_amount", "rate_overrides", "labour_quantity", "labour_per_opening", "transport_quantity", "transport_per_opening", "opening_rates", "notes", "revision_reason"], !locked);
  },
  enquiry(frm) {
    if (!frm.doc.enquiry || frm.doc.cost_sheet) return;
    frappe.db.get_value("NXG Enquiry", frm.doc.enquiry, "company").then((r) => {
      const company = (r.message || {}).company;
      if (!company) return;
      frappe.call({ method: "thinknxg_aluworks.api.estimation.default_cost_sheet", args: { company, estimate_date: frm.doc.estimate_date } }).then((res) => {
        if (res.message) frm.set_value("cost_sheet", res.message.name);
      });
    });
  },
  cost_sheet(frm) { nxg_est_sheet_defaults(frm); },
  labour_per_opening(frm) { nxg_est_shared_changed(frm, "labour_per_opening"); },
  transport_per_opening(frm) { nxg_est_shared_changed(frm, "transport_per_opening"); },
  estimate_date(frm) {
    if (!frm.doc.cost_sheet) return;
    frappe.call({ method: "thinknxg_aluworks.api.estimation.fetch_conversion_rate", args: { cost_sheet: frm.doc.cost_sheet, estimate_date: frm.doc.estimate_date } })
      .then((r) => { if ((r.message || {}).rate) frm.set_value("conversion_rate", r.message.rate); });
  },
  setup(frm) {
    frm.set_query("cost_sheet", () => ({ filters: { docstatus: 1, company: frm.doc.company || undefined } }));
  },
});

// a row typed by hand is individual; Labour Rate and Transport Amount are always quantity x rate
const nxg_est_row_edit = (frm, cdt, cdn) => {
  const row = locals[cdt][cdn];
  row.individual = 1;
  nxg_est_row_amounts(row);
  frm.refresh_field("opening_rates");
};
frappe.ui.form.on("NXG Estimate Opening Rate", {
  labour_quantity: nxg_est_row_edit,
  labour_per_opening: nxg_est_row_edit,
  transport_quantity: nxg_est_row_edit,
  transport_per_opening: nxg_est_row_edit,
});
