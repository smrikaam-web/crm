# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import set_request
from frappe.website.serve import get_response


class TestWebsiteRoutes(IntegrationTestCase):
	"""Regression tests for anonymous website routes, StudioAppRenderer guard, and critical CRM metadata."""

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

	def test_anonymous_error_route_returns_200(self):
		frappe.set_user("Guest")
		set_request(method="GET", path="/error")
		response = get_response("/error")
		self.assertEqual(response.status_code, 200)

	def test_website_routes_survive_missing_studio_app_table(self):
		import crm

		crm._patch_studio_app_renderer()
		orig_get_value = frappe.db.get_value

		def mock_get_value(doctype, *args, **kwargs):
			if doctype == "Studio App":
				raise frappe.db.TableMissingError("Studio App", "1146 Table tabStudio App does not exist")
			return orig_get_value(doctype, *args, **kwargs)

		frappe.set_user("Guest")
		with patch.object(frappe.db, "get_value", side_effect=mock_get_value):
			for path in ("/", "/login", "/robots.txt", "/error"):
				set_request(method="GET", path=path)
				response = get_response(path)
				self.assertEqual(response.status_code, 200, f"{path} returned {response.status_code}")

	def test_crm_lead_delete_guard_registered(self):
		doc_events = frappe.get_hooks("doc_events", app_name="crm")
		lead_events = doc_events.get("CRM Lead", {})
		self.assertIn("crm.api.security.guard_lead_delete", lead_events.get("on_trash", []))
		self.assertIn("crm.automation.events.on_lead_update", lead_events.get("on_update", []))

	def test_email_template_custom_fields_exist(self):
		meta = frappe.get_meta("Email Template")
		self.assertTrue(meta.has_field("enabled"))
		self.assertTrue(meta.has_field("reference_doctype"))

	def test_oauth_providers_guest_safe(self):
		from crm.api.auth import oauth_providers

		frappe.set_user("Guest")
		result = oauth_providers()
		self.assertIsInstance(result, list)
