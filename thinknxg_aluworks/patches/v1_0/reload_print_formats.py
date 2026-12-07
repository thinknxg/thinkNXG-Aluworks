"""Force-reload the shipped print formats, so a corrected template reaches sites that already have the app."""

import os

import frappe


def execute():
	root = frappe.get_app_path("thinknxg_aluworks")
	for module in sorted(os.listdir(root)):
		folder = os.path.join(root, module, "print_format")
		if not os.path.isdir(folder):
			continue
		for name in sorted(os.listdir(folder)):
			if os.path.exists(os.path.join(folder, name, name + ".json")):
				frappe.reload_doc(module, "print_format", name, force=True)
