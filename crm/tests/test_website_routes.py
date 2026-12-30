# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response


class TestWebsiteRoutes(IntegrationTestCase):
	"""Regression tests for anonymous website routes and critical CRM hooks."""

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_anonymous_login_returns_200(self):
		frappe.set_user("Guest")
		set_request(method="GET", path="/login")
		response = get_response("/login")
		self.assertEqual(response.status_code, 200)
		body = response.get_data(as_text=True)
		self.assertNotIn("There was an error building this page", body)

	def test_anonymous_home_returns_200(self):
		frappe.set_user("Guest")
		set_request(method="GET", path="/")
		response = get_response("/")
		self.assertEqual(response.status_code, 200)

	def test_anonymous_robots_txt_returns_200(self):
		frappe.set_user("Guest")
		set_request(method="GET", path="/robots.txt")
		response = get_response("/robots.txt")
		self.assertEqual(response.status_code, 200)

	def test_crm_lead_delete_guard_registered(self):
		doc_events = frappe.get_hooks("doc_events", app_name="crm")
		lead_events = doc_events.get("CRM Lead", {})
		self.assertIn("crm.api.security.guard_lead_delete", lead_events.get("on_trash", []))
		self.assertIn("crm.automation.events.on_lead_update", lead_events.get("on_update", []))

	def test_oauth_providers_guest_safe(self):
		from crm.api.auth import oauth_providers

		frappe.set_user("Guest")
		result = oauth_providers()
		self.assertIsInstance(result, list)
