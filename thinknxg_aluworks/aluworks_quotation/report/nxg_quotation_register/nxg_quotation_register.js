frappe.query_reports["NXG Quotation Register"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "enquiry", label: __("Enquiry"), fieldtype: "Link", options: "NXG Enquiry" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "\nDraft\nPending Approval\nApproved\nIssued\nAccepted\nRejected\nExpired\nSuperseded" },
    { fieldname: "from_date", label: __("From"), fieldtype: "Date" },
    { fieldname: "to_date", label: __("To"), fieldtype: "Date" },
  ],
};
