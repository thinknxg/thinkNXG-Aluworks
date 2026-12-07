frappe.query_reports["NXG Opening Schedule"] = {
  filters: [
    { fieldname: "enquiry", label: __("Enquiry"), fieldtype: "Link", options: "NXG Enquiry", reqd: 1 },
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "building", label: __("Building"), fieldtype: "Data" },
    { fieldname: "floor", label: __("Floor"), fieldtype: "Data" },
    { fieldname: "status", label: __("Status"), fieldtype: "Select", options: "Active\nSuperseded\nCancelled", default: "Active" },
    { fieldname: "floor_wise", label: __("Floor-wise Summary"), fieldtype: "Check", default: 0 },
  ],
};
