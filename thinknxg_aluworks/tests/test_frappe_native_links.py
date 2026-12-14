import frappe
from frappe.tests import IntegrationTestCase


class TestNativeLinks(IntegrationTestCase):
	def test_every_native_target_exists_in_the_installed_erp(self):
		from thinknxg_aluworks.config.native_navigation import targets

		for _m, _g, (_label, kind, target) in targets():
			self.assertTrue(frappe.db.exists(kind, target), f"{kind} {target} is not installed")

	def test_every_dashboard_group_item_and_internal_link_resolves(self):
		from thinknxg_aluworks import dashboards

		for name, spec in dashboards.DASH.items():
			self.assertTrue(frappe.db.exists("DocType", name), name)
			for items in (spec.get("groups") or {}).values():
				for item in items:
					self.assertTrue(frappe.db.exists("DocType", item), f"{name}: {item}")
			for target, fieldname in {**(spec.get("internal") or {}), **(spec.get("fieldnames") or {})}.items():
				self.assertTrue(frappe.db.exists("DocType", target), f"{name}: {target}")
				if target in (spec.get("fieldnames") or {}):
					self.assertTrue(frappe.get_meta(target).has_field(fieldname), f"{target}.{fieldname}")
			for target, fieldname in (spec.get("internal") or {}).items():
				self.assertTrue(frappe.get_meta(name).has_field(fieldname), f"{name}.{fieldname}")

	def test_the_connection_panels_are_assembled(self):
		for name, group_item in (("Purchase Order", "NXG Project BOQ"), ("Sales Order", "NXG Production Order"), ("Project", "NXG Project BOQ"),
								 ("NXG Project BOQ", "Purchase Order"), ("Work Order", "NXG Production Order")):
			data = frappe.get_meta(name).get_dashboard_data()
			items = [i for g in data.transactions for i in g.get("items", [])] + list(data.internal_links or {})
			self.assertIn(group_item, items, name)

	def test_aluworks_owns_the_documents_it_lists_and_keeps_the_hidden_ones_in_its_shell(self):
		from frappe.boot import get_bootinfo

		from thinknxg_aluworks.config.native_navigation import hidden_targets, targets
		from thinknxg_aluworks.setup import branding

		frappe.set_user("Administrator")
		info = get_bootinfo()
		canonical = info.canonical_shell["DocType"]
		for module, _group, (_label, kind, target) in targets():
			if kind == "DocType":
				self.assertEqual(canonical.get(target), module, target)
		boot = frappe._dict()
		branding.boot_session(boot)
		for module, (_label, _kind, target) in hidden_targets():
			self.assertEqual(boot.nxg_owned[target], module)
			self.assertIn(module, info.module_sidebars)

	def test_the_help_menu_and_footer_are_rebranded_without_touching_a_custom_one(self):
		from thinknxg_aluworks.setup import branding

		footer = frappe._dict(message='<a href="https://frappe.io/erpnext?source=via_email_footer">ERPNext</a>')
		branding.rebrand_email_footer(footer)
		self.assertNotIn("ERPNext", footer.message)
		self.assertIn("thinkNXG ERP", footer.message)
		own = frappe._dict(message="Dear customer, ERPNext is not mentioned in a frappe.io link here")
		branding.rebrand_email_footer(own)
		self.assertIn("ERPNext", own.message)
		branding.rebrand_help_menu()  # idempotent
		for row in frappe.get_all("Navbar Item", filters={"parentfield": "help_dropdown"}, fields=["item_label", "route"]):
			self.assertNotIn("Frappe Support", row.item_label or "")

	def test_the_links_exist_on_the_documents(self):
		for dt in ("Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt", "Purchase Invoice"):
			for field in ("nxg_boq", "nxg_requirement"):
				self.assertTrue(frappe.get_meta(dt).has_field(field), f"{dt}.{field}")
		for dt in ("Quotation", "Sales Order"):
			self.assertTrue(frappe.get_meta(dt).has_field("nxg_estimate"))
		for field in ("nxg_production_order", "nxg_project_opening", "nxg_configuration"):
			self.assertTrue(frappe.get_meta("Work Order").has_field(field))
		self.assertFalse(frappe.get_meta("Work Order").get_field("nxg_production_order").read_only)
		self.assertTrue(frappe.get_meta("Purchase Order").get_field("nxg_boq").read_only)

	def test_a_purchase_order_takes_the_boq_of_its_material_request(self):
		from thinknxg_aluworks.utils.doclinks import inherit

		boq = frappe.get_all("NXG Project BOQ", pluck="name", limit=1)
		mr = frappe.get_all("Material Request", filters={"docstatus": ["<", 2]}, pluck="name", limit=1)
		if not (boq and mr):
			return  # nothing to take it from on an empty site
		frappe.db.set_value("Material Request", mr[0], "nxg_boq", boq[0], update_modified=False)

		class Doc(dict):
			doctype = "Purchase Order"

			def set(self, key, value):
				self[key] = value

		po = Doc(nxg_boq=None, nxg_requirement=None, items=[frappe._dict(material_request=mr[0])])
		inherit(po)
		self.assertEqual(po["nxg_boq"], boq[0])
