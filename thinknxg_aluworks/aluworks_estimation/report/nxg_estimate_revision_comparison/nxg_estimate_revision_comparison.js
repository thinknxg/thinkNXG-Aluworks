frappe.query_reports["NXG Estimate Revision Comparison"] = {
  filters: [
    { fieldname: "old", label: __("Earlier Version"), fieldtype: "Link", options: "NXG Estimate", reqd: 1 },
    { fieldname: "new", label: __("Later Version"), fieldtype: "Link", options: "NXG Estimate", reqd: 1,
      get_query: () => { const o = frappe.query_report.get_filter_value("old"); return o ? { query: "thinknxg_aluworks.api.estimation.sibling_versions", filters: { estimate: o } } : {}; } },
  ],
};
