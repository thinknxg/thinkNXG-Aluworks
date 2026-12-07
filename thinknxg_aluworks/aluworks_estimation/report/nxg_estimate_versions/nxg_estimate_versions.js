frappe.query_reports["NXG Estimate Versions"] = {
  filters: [
    { fieldname: "enquiry", label: __("Enquiry"), fieldtype: "Link", options: "NXG Enquiry" },
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nCosted\nApproved\nSuperseded" },
  ],
};
