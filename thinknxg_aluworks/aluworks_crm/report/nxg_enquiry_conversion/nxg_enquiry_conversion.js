frappe.query_reports["NXG Enquiry Conversion"] = {
  filters: [
    { fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
    { fieldname: "from_date", label: __("From Date"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -12) },
    { fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today() },
    { fieldname: "group_by", label: __("Group By"), fieldtype: "Select", default: "Month",
      options: ["Month", "Sales Representative", "Enquiry Source", "Material Type", "Project Type"] },
  ],
};
