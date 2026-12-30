__version__ = "1.89.2"
__title__ = "Frappe CRM"


def _patch_communication_get_contacts():
	"""Ensure email synchronization never automatically creates Contact records in Smrikaam CRM."""
	try:
		import frappe.core.doctype.communication.communication as comm_module

		if not hasattr(comm_module, "_crm_original_get_contacts"):
			comm_module._crm_original_get_contacts = comm_module.get_contacts

			def _crm_safe_get_contacts(email_strings, auto_create_contact=False):
				# Smrikaam CRM Core Business Rule: Contacts must only be created through
				# intentional CRM operations (Admin CSV/Excel imports, Lead conversion,
				# or permitted manual creation). Email sync must NEVER auto-create Contacts.
				return comm_module._crm_original_get_contacts(email_strings, auto_create_contact=False)

			comm_module.get_contacts = _crm_safe_get_contacts
	except Exception:
		pass


def _patch_studio_app_renderer():
	"""Prevent missing Studio App table from returning HTTP 500 on all website routes in Frappe v16.

	In Frappe v16, `frappe.hooks.page_renderer` registers `StudioAppRenderer`, which runs on
	every website request (`/`, `/login`, `/robots.txt`, `/error`) before standard renderers.
	If `tabStudio App` is temporarily missing (e.g., pending migration or partial state),
	`find_app_for_path()` raises `TableMissingError` and breaks login site-wide.
	"""
	try:
		import frappe
		from frappe.studio.doctype.studio_app.studio_app import StudioAppRenderer

		if not hasattr(StudioAppRenderer, "_crm_original_find_app_for_path"):
			StudioAppRenderer._crm_original_find_app_for_path = StudioAppRenderer.find_app_for_path

			def _crm_safe_find_app_for_path(self):
				try:
					return StudioAppRenderer._crm_original_find_app_for_path(self)
				except (frappe.db.TableMissingError, frappe.DoesNotExistError):
					return None

			StudioAppRenderer.find_app_for_path = _crm_safe_find_app_for_path
	except Exception:
		pass


_patch_communication_get_contacts()
_patch_studio_app_renderer()
