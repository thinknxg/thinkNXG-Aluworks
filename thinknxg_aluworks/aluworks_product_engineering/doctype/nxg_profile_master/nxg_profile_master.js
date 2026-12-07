frappe.ui.form.on("NXG Profile Master", {
  setup(frm) {
    frm.set_query("product_series", () => {
      const filters = { disabled: 0 };
      if (frm.doc.material_technology) filters.material_technology = frm.doc.material_technology;
      return { filters };
    });
    frm.set_query("reinforcement_profile", () => ({
      filters: { profile_role: "Reinforcement", disabled: 0, name: ["!=", frm.doc.name || ""] },
    }));
  },
  material_technology(frm) {
    if (frm.doc.product_series) frm.set_value("product_series", null);
  },
});
