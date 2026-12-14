import os
import shutil

import frappe


def copy_impact_files():
	src = frappe.get_app_path("thinknxg_aluworks", "impact_files")
	dst = frappe.get_site_path("public", "files")
	os.makedirs(dst, exist_ok=True)
	for name in os.listdir(src):
		target = os.path.join(dst, name)
		if not os.path.exists(target):
			shutil.copy(os.path.join(src, name), target)
