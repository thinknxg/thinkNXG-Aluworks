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

// ---- Openings table: Download and Upload (Excel / CSV)
const NXG_SHEET_API = "thinknxg_aluworks.api.survey_sheet.";

function nxg_sheet_rows(frm) {
  return (frm.doc.measurements || []).map((r) => Object.assign({ idx: r.idx }, r));
}

function nxg_sheet_download(frm) {
  if (!(frm.doc.measurements || []).length) {
    frappe.msgprint({ title: __("Nothing to download"), message: __("The Openings table has no rows."), indicator: "orange" });
    return;
  }
  frappe.prompt(
    [{ fieldname: "fmt", label: __("File format"), fieldtype: "Select", options: "xlsx\ncsv", default: "xlsx", reqd: 1,
       description: __("xlsx opens in Excel; csv is plain UTF-8 text.") }],
    (v) => {
      const rows = nxg_sheet_rows(frm).map((r) => { delete r.parent; delete r.parenttype; return r; });
      open_url_post("/api/method/" + NXG_SHEET_API + "download_openings", { rows: JSON.stringify(rows), fmt: v.fmt });
    },
    __("Download Openings"), __("Download")
  );
}

function nxg_sheet_upload(frm) {
  let preview = null, payload = null;
  const dialog = new frappe.ui.Dialog({
    title: __("Upload Openings"),
    size: "extra-large",
    fields: [
      { fieldname: "file_html", fieldtype: "HTML", options:
        `<div class="form-group"><label class="control-label">${__("Excel (.xlsx) or CSV (.csv) file")}</label>
         <input type="file" class="form-control nxg-sheet-file" accept=".xlsx,.csv"/>
         <p class="help-box small text-muted" style="margin-top:6px">${__("Use a file from Download, or one with the same column headers. The first sheet is read and the first row holds the headers.")}</p></div>` },
      { fieldname: "mode", fieldtype: "Select", label: __("Openings already in the table"),
        options: [{ value: "skip", label: __("Leave unchanged") }, { value: "update", label: __("Update from the file (filled cells only)") }],
        default: "skip", change: () => payload && run_preview() },
      { fieldname: "preview_html", fieldtype: "HTML" },
    ],
    primary_action_label: __("Import"),
    primary_action: () => {
      const rows = (preview.rows || []).filter((r) => r.status === "new" || r.status === "update");
      if (!rows.length) return;
      const added = nxg_sheet_apply(frm, rows);
      dialog.hide();
      frappe.show_alert({ message: __("{0} openings imported ({1} new, {2} updated). Save the survey to keep them.", [rows.length, added.added, added.updated]), indicator: "green" }, 8);
    },
  });
  const render = () => {
    const w = dialog.fields_dict.preview_html.$wrapper;
    const esc = frappe.utils.escape_html;
    if (!preview) { w.html(""); dialog.get_primary_btn().prop("disabled", true); return; }
    const c = preview.counts, bad = (preview.file_errors || []).map((e) => `<li>${esc(e)}</li>`).join("");
    let html = "";
    if (bad) html += `<div class="alert alert-danger"><b>${__("The file cannot be imported")}</b><ul style="margin:6px 0 0 16px">${bad}</ul></div>`;
    if (!bad || (preview.rows || []).length) {
      html += `<p><span class="indicator-pill green">${__("New")}: ${c.new}</span> <span class="indicator-pill blue">${__("Update")}: ${c.update}</span>
               <span class="indicator-pill gray">${__("Unchanged")}: ${c.skip}</span> <span class="indicator-pill red">${__("Invalid")}: ${c.error}</span></p>`;
      const labels = Object.fromEntries((preview.columns || []).map((x) => [x.fieldname, x.label]));
      const cols = ["opening_ref", "floor", "room", "product_category", "quantity", "width", "height", "unit"].filter((f) => labels[f]);
      const shown = (preview.rows || []).slice(0, 200);
      html += `<div style="max-height:320px;overflow:auto"><table class="table table-bordered table-sm"><thead><tr><th>${__("Sheet row")}</th><th>${__("Result")}</th>` +
        cols.map((f) => `<th>${esc(labels[f])}</th>`).join("") + `<th>${__("Problems")}</th></tr></thead><tbody>` +
        shown.map((r) => `<tr><td>${r.sheet_row}</td><td>${esc({ new: __("New"), update: __("Update"), skip: __("Unchanged"), error: __("Invalid") }[r.status])}</td>` +
          cols.map((f) => `<td>${esc(r.values[f] == null ? "" : r.values[f])}</td>`).join("") +
          `<td class="text-danger">${(r.errors || []).map(esc).join("<br>")}</td></tr>`).join("") + `</tbody></table></div>`;
      if ((preview.rows || []).length > shown.length) html += `<p class="text-muted small">${__("Showing the first {0} rows.", [shown.length])}</p>`;
      if (c.error) html += `<p class="text-danger small">${__("Rows marked Invalid are not imported. Correct them in the file and upload again, or import the valid rows now.")}</p>`;
    }
    w.html(html);
    const n = c.new + c.update;
    dialog.get_primary_btn().prop("disabled", !n).text(n ? __("Import {0} openings", [n]) : __("Import"));
  };
  const run_preview = () => {
    frappe.call({
      method: NXG_SHEET_API + "preview_openings_upload", freeze: true, freeze_message: __("Checking the file..."),
      args: Object.assign({ existing: JSON.stringify(nxg_sheet_rows(frm)), enquiry: frm.doc.enquiry || "", mode: dialog.get_value("mode") }, payload),
      callback: (r) => { preview = r.message; render(); },
    });
  };
  dialog.show();
  render();
  dialog.$wrapper.on("change", ".nxg-sheet-file", function () {
    const file = this.files && this.files[0];
    preview = null; payload = null; render();
    if (!file) return;
    if (!/\.(xlsx|csv)$/i.test(file.name)) {
      preview = { counts: { new: 0, update: 0, skip: 0, error: 0 }, rows: [], file_errors: [__("Unsupported file format. Upload an .xlsx or .csv file.")] };
      render(); return;
    }
    const reader = new FileReader();
    reader.onload = () => { payload = { filename: file.name, content: reader.result }; run_preview(); };
    reader.readAsDataURL(file);
  });
}

function nxg_sheet_apply(frm, rows) {
  let added = 0, updated = 0;
  // Rows to update are found by their current position before anything moves.
  const targets = new Map(rows.filter((r) => r.status === "update").map((r) => [r, (frm.doc.measurements || []).find((x) => x.idx === r.target_idx)]));
  // A new survey starts with one empty row; it would fail the mandatory check once real rows arrive, so it is dropped first.
  const empty = (r) => !(r.floor || r.room || r.opening_ref || r.opening_series || r.building || r.width || r.height || r.remarks);
  if (rows.some((r) => r.status === "new") && (frm.doc.measurements || []).some(empty)) {
    frm.doc.measurements = frm.doc.measurements.filter((r) => !empty(r));
    frm.doc.measurements.forEach((r, i) => { r.idx = i + 1; });
  }
  rows.forEach((r) => {
    let row;
    if (r.status === "update") {
      row = targets.get(r);
      if (!row) return;
      updated++;
    } else {
      row = frm.add_child("measurements");
      added++;
    }
    Object.keys(r.values).forEach((f) => { row[f] = r.values[f]; });  // set directly: the series is not cleared by the system change handler
  });
  frm.refresh_field("measurements");
  (frm.doc.measurements || []).forEach((row) => nxg_row_to_mm(frm, row.doctype, row.name));
  nxg_totals(frm);
  frm.dirty();
  return { added, updated };
}

frappe.ui.form.on("NXG Site Survey", {
  refresh(frm) {
    const grid = frm.fields_dict.measurements && frm.fields_dict.measurements.grid;
    if (!grid) return;
    grid.add_custom_button(__("Download"), () => nxg_sheet_download(frm));
    if (frm.doc.docstatus === 0) grid.add_custom_button(__("Upload"), () => nxg_sheet_upload(frm));
  },
});
