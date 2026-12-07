import frappe


BOOKING_HUB_ROLE = "Booking Hub User"
TARGET_USER = "seetha@smrikaam.com"


def execute():
	"""Create the Booking Hub User role and assign it exclusively to seetha@smrikaam.com."""
	if not frappe.db.exists("Role", BOOKING_HUB_ROLE):
		role_doc = frappe.get_doc(
			{
				"doctype": "Role",
				"role_name": BOOKING_HUB_ROLE,
				"desk_access": 0,
				"is_custom": 1,
			}
		)
		role_doc.insert(ignore_permissions=True)

	if frappe.db.exists("User", TARGET_USER):
		user_doc = frappe.get_doc("User", TARGET_USER)
		user_doc.enabled = 1
		user_doc.role_profile_name = None
		user_doc.set("roles", [{"role": BOOKING_HUB_ROLE}])
		user_doc.save(ignore_permissions=True)
	else:
		user_doc = frappe.get_doc(
			{
				"doctype": "User",
				"email": TARGET_USER,
				"first_name": "Seetha",
				"enabled": 1,
				"user_type": "System User",
				"send_welcome_email": 0,
				"roles": [{"role": BOOKING_HUB_ROLE}],
			}
		)
		user_doc.insert(ignore_permissions=True)
