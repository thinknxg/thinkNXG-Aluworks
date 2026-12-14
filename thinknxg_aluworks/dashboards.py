"""Connections panels: thinkNXG ERP documents show the Aluworks documents linked to them, and the other way round.

DASH lists, per document, the documents that link to it (groups, with the link field when it is not the document's usual one) and the
documents it links to (internal). The Aluworks documents use their own {doctype}_dashboard.py, which calls nxg_data();
thinkNXG ERP documents are extended through the override_doctype_dashboards hook, so thinkNXG ERP itself is not changed.
"""

DASH = {'Customer': {'fieldnames': {'NXG Dispatch Note': 'customer', 'NXG Enquiry': 'customer', 'NXG Quotation': 'customer'},
			  'groups': {'Aluworks': ['NXG Enquiry', 'NXG Quotation', 'NXG Dispatch Note']}},
 'Delivery Note': {'fieldnames': {'NXG Dispatch Note': 'delivery_note'}, 'groups': {'Aluworks': ['NXG Dispatch Note']}},
 'Lead': {'fieldnames': {'NXG Enquiry': 'lead'}, 'groups': {'Aluworks': ['NXG Enquiry']}},
 'Material Request': {'internal': {'NXG Material Requirement': 'nxg_requirement', 'NXG Project BOQ': 'nxg_boq'}},
 'NXG BOQ Revision Request': {'fieldname': 'nxg_boq_revision_request', 'fieldnames': {}, 'groups': {}, 'internal': {'Project': 'project'}},
 'NXG Budget Revision Request': {'fieldname': 'nxg_budget_revision_request',
								 'fieldnames': {},
								 'groups': {},
								 'internal': {'Project': 'project'}},
 'NXG Cutting Plan': {'fieldname': 'nxg_cutting_plan', 'fieldnames': {}, 'groups': {}, 'internal': {'Sales Order': 'sales_order'}},
 'NXG Dispatch Note': {'fieldname': 'nxg_dispatch_note',
					   'fieldnames': {},
					   'groups': {},
					   'internal': {'Customer': 'customer', 'Delivery Note': 'delivery_note', 'Sales Order': 'sales_order'}},
 'NXG EInvoice Record': {'fieldname': 'nxg_einvoice_record',
						 'fieldnames': {},
						 'groups': {},
						 'internal': {'Sales Invoice': 'sales_invoice'}},
 'NXG Enquiry': {'fieldname': 'nxg_enquiry',
				 'fieldnames': {'Quotation': 'nxg_enquiry', 'Sales Order': 'nxg_enquiry'},
				 'groups': {'Selling': ['Quotation', 'Sales Order']},
				 'internal': {'Customer': 'customer', 'Lead': 'lead', 'Prospect': 'prospect'}},
 'NXG Estimate': {'fieldname': 'nxg_estimate',
				  'fieldnames': {'Quotation': 'nxg_estimate', 'Sales Order': 'nxg_estimate'},
				  'groups': {'Selling': ['Quotation', 'Sales Order']},
				  'internal': {}},
 'NXG Installation Job': {'fieldname': 'nxg_installation_job', 'fieldnames': {}, 'groups': {}, 'internal': {'Sales Order': 'sales_order'}},
 'NXG Material Requirement': {'fieldname': 'nxg_material_requirement',
							  'fieldnames': {'Material Request': 'nxg_requirement',
											 'Purchase Invoice': 'nxg_requirement',
											 'Purchase Order': 'nxg_requirement',
											 'Purchase Receipt': 'nxg_requirement',
											 'Request for Quotation': 'nxg_requirement',
											 'Supplier Quotation': 'nxg_requirement'},
							  'groups': {'Procurement': ['Material Request',
														 'Request for Quotation',
														 'Supplier Quotation',
														 'Purchase Order',
														 'Purchase Receipt',
														 'Purchase Invoice']},
							  'internal': {'Sales Order': 'sales_order'}},
 'NXG Product Configuration': {'fieldname': 'nxg_product_configuration',
							   'fieldnames': {'Work Order': 'nxg_configuration'},
							   'groups': {'Manufacturing': ['Work Order']},
							   'internal': {}},
 'NXG Production Order': {'fieldname': 'nxg_production_order',
						  'fieldnames': {'Work Order': 'nxg_production_order'},
						  'groups': {'Manufacturing': ['Work Order']},
						  'internal': {'Sales Order': 'sales_order', 'Stock Entry': 'stock_entry'}},
 'NXG Project BOQ': {'fieldname': 'nxg_project_boq',
					 'fieldnames': {'Material Request': 'nxg_boq',
									'Purchase Invoice': 'nxg_boq',
									'Purchase Order': 'nxg_boq',
									'Purchase Receipt': 'nxg_boq',
									'Request for Quotation': 'nxg_boq',
									'Supplier Quotation': 'nxg_boq'},
					 'groups': {'Procurement': ['Material Request',
												'Request for Quotation',
												'Supplier Quotation',
												'Purchase Order',
												'Purchase Receipt',
												'Purchase Invoice']},
					 'internal': {'Project': 'project', 'Sales Order': 'sales_order'}},
 'NXG Project Budget': {'fieldname': 'nxg_project_budget',
						'fieldnames': {},
						'groups': {},
						'internal': {'Project': 'project', 'Sales Order': 'sales_order'}},
 'NXG Project Opening': {'fieldname': 'nxg_project_opening',
						 'fieldnames': {'Work Order': 'nxg_project_opening'},
						 'groups': {'Manufacturing': ['Work Order']},
						 'internal': {}},
 'NXG Project Revision': {'fieldname': 'nxg_project_revision', 'fieldnames': {}, 'groups': {}, 'internal': {'Project': 'project'}},
 'NXG QC Inspection': {'fieldname': 'nxg_qc_inspection', 'fieldnames': {}, 'groups': {}, 'internal': {'Sales Order': 'sales_order'}},
 'NXG Quotation': {'fieldname': 'nxg_quotation',
				   'fieldnames': {},
				   'groups': {},
				   'internal': {'Customer': 'customer', 'Quotation': 'erp_quotation', 'Sales Order': 'sales_order'}},
 'NXG Service Request': {'fieldname': 'nxg_service_request',
						 'fieldnames': {},
						 'groups': {},
						 'internal': {'Sales Invoice': 'sales_invoice', 'Sales Order': 'sales_order'}},
 'NXG Snag': {'fieldname': 'nxg_snag', 'fieldnames': {}, 'groups': {}, 'internal': {'Sales Order': 'sales_order'}},
 'NXG Stock Reservation': {'fieldname': 'nxg_stock_reservation',
						   'fieldnames': {},
						   'groups': {},
						   'internal': {'Sales Order': 'sales_order'}},
 'NXG Warranty': {'fieldname': 'nxg_warranty', 'fieldnames': {}, 'groups': {}, 'internal': {'Sales Order': 'sales_order'}},
 'Project': {'groups': {'Aluworks': ['NXG Project BOQ',
									 'NXG Project Budget',
									 'NXG Project Revision',
									 'NXG BOQ Revision Request',
									 'NXG Budget Revision Request']}},
 'Purchase Invoice': {'internal': {'NXG Material Requirement': 'nxg_requirement', 'NXG Project BOQ': 'nxg_boq'}},
 'Purchase Order': {'internal': {'NXG Material Requirement': 'nxg_requirement', 'NXG Project BOQ': 'nxg_boq'}},
 'Purchase Receipt': {'internal': {'NXG Material Requirement': 'nxg_requirement', 'NXG Project BOQ': 'nxg_boq'}},
 'Quotation': {'fieldnames': {'NXG Quotation': 'erp_quotation'},
			   'groups': {'Aluworks': ['NXG Quotation']},
			   'internal': {'NXG Enquiry': 'nxg_enquiry', 'NXG Estimate': 'nxg_estimate', 'NXG Quotation': 'nxg_quotation'}},
 'Request for Quotation': {'internal': {'NXG Material Requirement': 'nxg_requirement', 'NXG Project BOQ': 'nxg_boq'}},
 'Sales Invoice': {'fieldnames': {'NXG EInvoice Record': 'sales_invoice', 'NXG Service Request': 'sales_invoice'},
				   'groups': {'Aluworks': ['NXG Service Request', 'NXG EInvoice Record']}},
 'Sales Order': {'groups': {'Aluworks': ['NXG Project BOQ',
										 'NXG Material Requirement',
										 'NXG Project Budget',
										 'NXG Stock Reservation',
										 'NXG Production Order',
										 'NXG Cutting Plan',
										 'NXG QC Inspection',
										 'NXG Dispatch Note',
										 'NXG Installation Job',
										 'NXG Snag',
										 'NXG Warranty',
										 'NXG Service Request']},
				 'internal': {'NXG Enquiry': 'nxg_enquiry', 'NXG Estimate': 'nxg_estimate', 'NXG Quotation': 'nxg_quotation'}},
 'Stock Entry': {'internal': {'NXG Production Order': 'nxg_production_order'}},
 'Supplier Quotation': {'internal': {'NXG Material Requirement': 'nxg_requirement', 'NXG Project BOQ': 'nxg_boq'}},
 'Work Order': {'internal': {'NXG Product Configuration': 'nxg_configuration',
							 'NXG Production Order': 'nxg_production_order',
							 'NXG Project Opening': 'nxg_project_opening'}}}


def merge(data, name):
	"""Add the Aluworks groups and links of `name` to a dashboard `data` and return it."""
	spec = DASH.get(name) or {}
	data = dict(data or {})
	groups = [dict(g) for g in data.get("transactions") or []]
	for label, items in (spec.get("groups") or {}).items():
		group = next((g for g in groups if g.get("label") == label), None)
		if group is None:
			groups.append({"label": label, "items": list(items)})
		else:
			have = list(group.get("items") or [])
			group["items"] = have + [i for i in items if i not in have]
	data["transactions"] = groups
	non_standard = dict(data.get("non_standard_fieldnames") or {})
	non_standard.update(spec.get("fieldnames") or {})
	data["non_standard_fieldnames"] = non_standard
	internal = dict(data.get("internal_links") or {})
	internal.update(spec.get("internal") or {})
	data["internal_links"] = internal
	if not data.get("fieldname"):
		data["fieldname"] = spec.get("fieldname") or name.lower().replace(" ", "_")
	return data


def nxg_data(name):
	return merge({}, name)


def customer(data):
	return merge(data, 'Customer')


def delivery_note(data):
	return merge(data, 'Delivery Note')


def lead(data):
	return merge(data, 'Lead')


def material_request(data):
	return merge(data, 'Material Request')


def project(data):
	return merge(data, 'Project')


def purchase_invoice(data):
	return merge(data, 'Purchase Invoice')


def purchase_order(data):
	return merge(data, 'Purchase Order')


def purchase_receipt(data):
	return merge(data, 'Purchase Receipt')


def quotation(data):
	return merge(data, 'Quotation')


def request_for_quotation(data):
	return merge(data, 'Request for Quotation')


def sales_invoice(data):
	return merge(data, 'Sales Invoice')


def sales_order(data):
	return merge(data, 'Sales Order')


def stock_entry(data):
	return merge(data, 'Stock Entry')


def supplier_quotation(data):
	return merge(data, 'Supplier Quotation')


def work_order(data):
	return merge(data, 'Work Order')


HOOKS = {'Customer': 'customer', 'Delivery Note': 'delivery_note', 'Lead': 'lead', 'Material Request': 'material_request', 'Project': 'project', 'Purchase Invoice': 'purchase_invoice', 'Purchase Order': 'purchase_order', 'Purchase Receipt': 'purchase_receipt', 'Quotation': 'quotation', 'Request for Quotation': 'request_for_quotation', 'Sales Invoice': 'sales_invoice', 'Sales Order': 'sales_order', 'Stock Entry': 'stock_entry', 'Supplier Quotation': 'supplier_quotation', 'Work Order': 'work_order'}
