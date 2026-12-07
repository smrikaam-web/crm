import frappe
from frappe.query_builder import Order

from crm.utils import is_booking_hub_only_user

BOOKING_HUB_NOTIFICATION_DOCTYPES = ("Website Booking", "Candidate Application")


@frappe.whitelist()
def get_notifications():
	user = frappe.session.user
	if not user or user == "Guest":
		return []

	Notification = frappe.qb.DocType("CRM Notification")
	query = (
		frappe.qb.from_(Notification)
		.select("*")
		.where(Notification.to_user == user)
		.orderby("creation", order=Order.desc)
	)
	if is_booking_hub_only_user(user):
		query = query.where(Notification.reference_doctype.isin(BOOKING_HUB_NOTIFICATION_DOCTYPES))
	notifications = query.run(as_dict=True)

	booking_names = [
		n.reference_name
		for n in notifications
		if n.reference_doctype == "Website Booking" and n.reference_name
	]
	booking_types = {}
	if booking_names:
		for row in frappe.get_all(
			"Website Booking",
			filters={"name": ["in", booking_names]},
			fields=["name", "submission_type"],
		):
			booking_types[row.name] = row.submission_type

	user_names = {}
	_notifications = []
	for notification in notifications:
		from_user = notification.from_user
		if from_user and from_user not in user_names:
			user_names[from_user] = frappe.get_value("User", from_user, "full_name") or from_user

		ref_doctype = notification.reference_doctype
		if ref_doctype == "CRM Deal":
			mapped_ref_doctype = "deal"
			route_name = "Deal"
		elif ref_doctype == "Contact":
			mapped_ref_doctype = "contact"
			route_name = "Contact"
		elif ref_doctype == "Candidate Application":
			mapped_ref_doctype = "candidate_application"
			route_name = "CandidateApplicationDetail"
		elif ref_doctype == "Website Booking":
			mapped_ref_doctype = "booking"
			route_name = "BookingDetail"
		else:
			mapped_ref_doctype = "lead"
			route_name = "Lead"

		_notifications.append(
			{
				"name": notification.name,
				"creation": notification.creation,
				"from_user": {
					"name": notification.from_user,
					"full_name": user_names.get(notification.from_user) or notification.from_user,
				},
				"type": notification.type,
				"to_user": notification.to_user,
				"read": bool(notification.read),
				"hash": get_hash(notification),
				"notification_text": notification.notification_text,
				"notification_type_doctype": notification.notification_type_doctype,
				"notification_type_doc": notification.notification_type_doc,
				"comment": notification.comment,
				"reference_doctype": mapped_ref_doctype,
				"reference_name": notification.reference_name,
				"route_name": route_name,
			}
		)

	return _notifications


@frappe.whitelist()
def mark_as_read(doc: str | None = None, notification_name: str | None = None):
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(frappe._("Not permitted"), frappe.PermissionError)

	Notification = frappe.qb.DocType("CRM Notification")
	booking_hub_only = is_booking_hub_only_user(user)

	if notification_name:
		where_cond = (Notification.name == notification_name) & (Notification.to_user == user)
		if booking_hub_only:
			where_cond = where_cond & Notification.reference_doctype.isin(BOOKING_HUB_NOTIFICATION_DOCTYPES)
		(frappe.qb.update(Notification).set(Notification.read, 1).where(where_cond)).run()
		frappe.publish_realtime("crm_notification", user=user)
		return {"success": True}

	if doc:
		where_cond = (
			(Notification.to_user == user)
			& (Notification.read == 0)
			& ((Notification.comment == doc) | (Notification.notification_type_doc == doc))
		)
		if booking_hub_only:
			where_cond = where_cond & Notification.reference_doctype.isin(BOOKING_HUB_NOTIFICATION_DOCTYPES)
		(frappe.qb.update(Notification).set(Notification.read, 1).where(where_cond)).run()
		frappe.publish_realtime("crm_notification", user=user)
		return {"success": True}

	# Mark all unread notifications for current user as read
	where_cond = (Notification.to_user == user) & (Notification.read == 0)
	if booking_hub_only:
		where_cond = where_cond & Notification.reference_doctype.isin(BOOKING_HUB_NOTIFICATION_DOCTYPES)
	(frappe.qb.update(Notification).set(Notification.read, 1).where(where_cond)).run()
	frappe.publish_realtime("crm_notification", user=user)
	return {"success": True}


@frappe.whitelist()
def mark_all_as_read():
	return mark_as_read()


@frappe.whitelist()
def get_unread_count():
	user = frappe.session.user
	if not user or user == "Guest":
		return 0
	filters = {"to_user": user, "read": 0}
	if is_booking_hub_only_user(user):
		filters["reference_doctype"] = ["in", list(BOOKING_HUB_NOTIFICATION_DOCTYPES)]
	return frappe.db.count("CRM Notification", filters)


def get_hash(notification):
	_hash = ""
	if notification.type == "Mention" and notification.notification_type_doc:
		_hash = "#" + notification.notification_type_doc
		if notification.notification_type_doctype == "FCRM Note":
			_hash = "#notes"

	if notification.type == "WhatsApp":
		_hash = "#whatsapp"

	if notification.type == "Assignment" and notification.notification_type_doctype == "CRM Task":
		_hash = "#tasks"
		if "has been removed by" in (notification.message or ""):
			_hash = ""
	return _hash
