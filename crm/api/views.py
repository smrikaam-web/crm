import frappe
from pypika import Criterion

from crm.utils import is_booking_hub_only_user


@frappe.whitelist()
def get_views(doctype: str):
	if is_booking_hub_only_user():
		return []
	View = frappe.qb.DocType("CRM View Settings")
	query = (
		frappe.qb.from_(View)
		.select("*")
		.where(Criterion.any([View.user == "", View.user == frappe.session.user]))
	)
	if doctype:
		query = query.where(View.dt == doctype)
	views = query.run(as_dict=True)
	return views
