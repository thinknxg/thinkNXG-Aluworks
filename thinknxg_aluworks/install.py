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
	ensure_roles()
	create_master_data()
	create_layout_templates()
	create_aluworks_custom_fields()
	branding.apply()
	revision_service.setup()
	ensure_workflows()
