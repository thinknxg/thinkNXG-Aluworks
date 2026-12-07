frappe.query_reports["NXG Warranty Expiry"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nActive\nExpired\nVoid" },
    { fieldname: "within_days", label: __("Ending Within (days)"), fieldtype: "Int", description: __("Active warranties whose last cover day falls within this many days") },
  ],
};
