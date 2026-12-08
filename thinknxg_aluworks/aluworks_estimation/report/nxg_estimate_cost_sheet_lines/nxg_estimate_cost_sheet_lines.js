frappe.query_reports["NXG Estimate Cost Sheet Lines"] = {
  filters: [
    { fieldname: "estimate", label: __("Estimate"), fieldtype: "Link", options: "NXG Estimate", reqd: 1 },
    { fieldname: "group", label: __("Show"), fieldtype: "Select", options: "All\nMaterials\nLabour and Conversion", default: "All" },
    { fieldname: "opening", label: __("Opening"), fieldtype: "Link", options: "NXG Project Opening" },
  ],
};
