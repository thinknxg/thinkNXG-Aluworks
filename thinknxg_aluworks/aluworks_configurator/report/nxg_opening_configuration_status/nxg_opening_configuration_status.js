frappe.query_reports["NXG Opening Configuration Status"] = {
  filters: [
    { fieldname: "enquiry", label: __("Enquiry"), fieldtype: "Link", options: "NXG Enquiry", reqd: 1 },
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
  ],
};
