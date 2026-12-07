frappe.query_reports["NXG E-Invoice Status"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nNot Ready\nReady\nHanded Over" },
    { fieldname: "scheme", label: __("Scheme"), fieldtype: "Data" },
  ],
};
