import frappe

from thinknxg_aluworks.setup.master_data import create_master_data
from thinknxg_aluworks.setup.custom_fields import create_aluworks_custom_fields
from thinknxg_aluworks.setup.layouts import create_layout_templates
from thinknxg_aluworks.setup.roles import ensure_roles
from thinknxg_aluworks.workflows.setup import ensure_workflows
from thinknxg_aluworks.setup import branding
from thinknxg_aluworks.revision import service as revision_service


def before_install():
	ensure_roles()


def after_install():
	create_master_data()
	create_layout_templates()
	create_aluworks_custom_fields()
	branding.apply()
	revision_service.setup()
	ensure_workflows()


def after_migrate():
	from thinknxg_aluworks.setup.impact_files import copy_impact_files
	copy_impact_files()
	from thinknxg_aluworks.setup.impact_print_formats import set_impact_print_formats
	set_impact_print_formats()
	from thinknxg_aluworks.setup.imf_purchase_order import create_imf_purchase_order_fields
	create_imf_purchase_order_fields()
	from thinknxg_aluworks.setup.imf_job_order import create_imf_job_order_fields
	create_imf_job_order_fields()
	from thinknxg_aluworks.setup.imf_quotation import create_imf_quotation_fields
	create_imf_quotation_fields()
	ensure_roles()
	create_master_data()
	create_layout_templates()
	create_aluworks_custom_fields()
	branding.apply()
	revision_service.setup()
	ensure_workflows()
