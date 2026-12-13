import frappe
from frappe import _

ALLOWED = ("System Manager", "thinkNXG Administrator")


@frappe.whitelist()
def load_demo_data():
	"""Start the UAE demonstration load as a background job. Administrators only."""
	frappe.only_for(ALLOWED)
	from thinknxg_aluworks.demo import loader

	problem = loader.check_ready()
	if problem:
		frappe.throw(_(problem))
	frappe.cache.set_value(loader.CACHE_KEY, {"state": "running", "message": "Queued", "percent": 0}, expires_in_sec=7 * 24 * 3600)
	frappe.enqueue(
		"thinknxg_aluworks.demo.loader.run_job", queue="long", timeout=3600, job_id=f"nxg_demo_load_{frappe.generate_hash(length=6)}", user=frappe.session.user
	)
	return {"queued": True}


@frappe.whitelist()
def demo_status():
	frappe.only_for(ALLOWED)
	from thinknxg_aluworks.demo import loader

	return loader.status() | {"problem": loader.check_ready() if loader.status()["state"] != "running" else ""}


@frappe.whitelist()
def remove_demo_data():
	"""Remove the demonstration dataset as a background job. Administrators only."""
	frappe.only_for(ALLOWED)
	from thinknxg_aluworks.demo import loader

	st = loader.status()
	if st["state"] == "running":
		frappe.throw(_("A demo job is already running."))
	if not st["loaded"]:
		frappe.throw(_("There is no demo data on this site."))
	frappe.cache.set_value(loader.CACHE_KEY, {"state": "running", "message": "Queued", "percent": 0}, expires_in_sec=7 * 24 * 3600)
	frappe.enqueue(
		"thinknxg_aluworks.demo.loader.run_remove_job", queue="long", timeout=3600, job_id=f"nxg_demo_remove_{frappe.generate_hash(length=6)}", user=frappe.session.user
	)
	return {"queued": True}
