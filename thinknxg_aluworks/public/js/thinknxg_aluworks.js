frappe.provide("thinknxg_aluworks");

// Client-side mirror of thinknxg_aluworks.utils.units (UX only; the server is authoritative).
thinknxg_aluworks.MM_PER_UNIT = { mm: 1, cm: 10, m: 1000, in: 25.4, ft: 304.8 };

thinknxg_aluworks.convert_length = function (value, from_unit, to_unit) {
  const f = thinknxg_aluworks.MM_PER_UNIT[from_unit];
  const t = thinknxg_aluworks.MM_PER_UNIT[to_unit];
  if (!f || !t || !isFinite(Number(value))) return null;
  return Math.round(((Number(value) * f) / t) * 1000) / 1000;
};

function nxg_wf_reason(frm, reasons) {
  const cfg = reasons[frm.selected_workflow_action];
  if (!cfg) return;
  return new Promise((resolve, reject) => {
    frappe.dom.unfreeze();
    let given = false;
    const d = frappe.prompt(
      { fieldname: "reason", fieldtype: "Small Text", label: __(cfg.label || "Reason"), reqd: 1 },
      (v) => {
        given = true;
        frappe.dom.freeze();
        frm.set_value(cfg.field, v.reason).then(() => frm.save()).then(resolve, reject);
      },
      __(frm.selected_workflow_action), __("Continue"));
    d.onhide = () => { if (!given) reject(); };
  });
}
