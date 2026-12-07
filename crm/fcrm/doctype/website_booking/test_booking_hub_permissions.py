import frappe
from frappe.tests.utils import FrappeTestCase

from crm.api import check_app_permission
from crm.api.booking_hub import (
	add_source,
	get_booking_hub_summary,
	get_bookings,
	test_connection,
)
from crm.api.candidate_application import get_candidate_applications
from crm.api.daily_allocation import get_daily_allocation_summary
from crm.api.dashboard import get_dashboard
from crm.api.notifications import get_notifications, get_unread_count, mark_as_read
from crm.api.session import get_organizations, get_session_role_flags
from crm.patches.v1_0.setup_booking_hub_user_role import BOOKING_HUB_ROLE, TARGET_USER, execute


class TestBookingHubUserPermissions(FrappeTestCase):
	def setUp(self):
		super().setUp()
		execute()
		frappe.set_user("Administrator")

		if not frappe.db.exists("User", "sales_perm_test@example.com"):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": "sales_perm_test@example.com",
					"first_name": "Sales",
					"enabled": 1,
					"user_type": "System User",
					"send_welcome_email": 0,
					"roles": [{"role": "Sales User"}],
				}
			)
			user.insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def test_role_assigned_only_to_seetha(self):
		holders = frappe.get_all(
			"Has Role",
			filters={"role": BOOKING_HUB_ROLE, "parenttype": "User"},
			pluck="parent",
		)
		self.assertEqual(holders, [TARGET_USER])
		self.assertEqual(
			[r for r in frappe.get_roles(TARGET_USER) if r not in ("All", "Guest", "Desk User")],
			[BOOKING_HUB_ROLE],
		)

	def test_seetha_can_access_booking_hub_only(self):
		frappe.set_user(TARGET_USER)

		self.assertTrue(check_app_permission())
		flags = get_session_role_flags()
		self.assertTrue(flags["is_booking_hub_only"])

		summary = get_booking_hub_summary()
		self.assertIn("counts", summary)
		bookings = get_bookings()
		self.assertIn("bookings", bookings)
		apps = get_candidate_applications()
		self.assertIn("items", apps)

		self.assertTrue(frappe.has_permission("Website Booking", "read", user=TARGET_USER))
		self.assertTrue(frappe.has_permission("Website Booking Source", "read", user=TARGET_USER))
		self.assertTrue(frappe.has_permission("Candidate Application", "read", user=TARGET_USER))

	def test_seetha_blocked_from_other_crm_modules_and_manager_apis(self):
		frappe.set_user(TARGET_USER)

		for doctype in ("CRM Lead", "CRM Deal", "CRM Task", "CRM Call Log", "CRM Organization"):
			self.assertFalse(
				frappe.has_permission(doctype, "read", user=TARGET_USER),
				f"Booking Hub User should not read {doctype}",
			)

		# Contact grants Desk User / All at DocPerm level in Frappe core, so verify
		# CRM's Contact permission query & doc-level hooks block all Contacts.
		self.assertEqual(frappe.get_list("Contact", pluck="name"), [])
		any_contact = frappe.db.get_value("Contact", {}, "name")
		if any_contact:
			self.assertFalse(frappe.has_permission("Contact", "read", doc=any_contact, user=TARGET_USER))

		with self.assertRaises(frappe.PermissionError):
			get_dashboard()

		with self.assertRaises(frappe.PermissionError):
			get_daily_allocation_summary()

		with self.assertRaises(frappe.PermissionError):
			get_organizations()

		with self.assertRaises(frappe.PermissionError):
			add_source("Unauthorized", "unauth.example.com")

		with self.assertRaises(frappe.PermissionError):
			test_connection("src_smrikaam_workforce")

	def test_notifications_filtered_to_booking_hub_only_for_seetha(self):
		booking_notif = frappe.get_doc(
			{
				"doctype": "CRM Notification",
				"to_user": TARGET_USER,
				"from_user": "Administrator",
				"type": "Assignment",
				"notification_text": "New Website Booking",
				"reference_doctype": "Website Booking",
				"reference_name": "WB-TEST-001",
				"read": 0,
			}
		)
		booking_notif.flags.ignore_links = True
		booking_notif.insert(ignore_permissions=True)

		lead_notif = frappe.get_doc(
			{
				"doctype": "CRM Notification",
				"to_user": TARGET_USER,
				"from_user": "Administrator",
				"type": "Assignment",
				"notification_text": "New Lead Assigned",
				"reference_doctype": "CRM Lead",
				"reference_name": "LEAD-TEST-001",
				"read": 0,
			}
		)
		lead_notif.flags.ignore_links = True
		lead_notif.insert(ignore_permissions=True)

		frappe.set_user(TARGET_USER)
		visible = get_notifications()
		visible_names = {n["name"] for n in visible}
		self.assertIn(booking_notif.name, visible_names)
		self.assertNotIn(lead_notif.name, visible_names)
		self.assertEqual(get_unread_count(), 1)

		mark_as_read()
		self.assertEqual(get_unread_count(), 0)
		self.assertEqual(frappe.db.get_value("CRM Notification", lead_notif.name, "read"), 0)

	def test_sales_user_retains_existing_permissions(self):
		frappe.set_user("sales_perm_test@example.com")
		self.assertTrue(check_app_permission())
		self.assertTrue(frappe.has_permission("CRM Lead", "read", user="sales_perm_test@example.com"))
		self.assertTrue(frappe.has_permission("CRM Deal", "read", user="sales_perm_test@example.com"))
		self.assertFalse(get_session_role_flags()["is_booking_hub_only"])
