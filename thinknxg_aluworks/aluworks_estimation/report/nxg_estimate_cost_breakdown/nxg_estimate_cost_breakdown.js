frappe.query_reports["NXG Estimate Cost Breakdown"] = {
  filters: [
    { fieldname: "estimate", label: __("Estimate"), fieldtype: "Link", options: "NXG Estimate", reqd: 1 },
  ],
};
