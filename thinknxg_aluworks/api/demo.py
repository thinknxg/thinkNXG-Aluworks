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
		"thinknxg_aluworks.demo.loader.run_job", queue="long", timeout=3600, job_id="nxg_demo_load", deduplicate=True, user=frappe.session.user
	)
	return {"queued": True}


@frappe.whitelist()
def demo_status():
	frappe.only_for(ALLOWED)
	from thinknxg_aluworks.demo import loader

	return loader.status() | {"problem": loader.check_ready() if loader.status()["state"] != "running" else ""}
