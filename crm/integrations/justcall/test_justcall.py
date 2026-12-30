# Copyright (c) 2026, Smrikaam and Contributors
# See license.txt

import hashlib
import hmac
import json
from unittest.mock import MagicMock, patch
from urllib.parse import quote

import frappe
from crm.integrations.api import is_call_integration_enabled, set_default_calling_medium
from crm.integrations.justcall.api import (
	check_justcall_configuration,
	get_available_numbers,
	initiate_call,
	set_default_number,
	sync_phone_numbers,
	test_connection,
	toggle_number_status,
	webhook,
)
from crm.integrations.justcall.client import (
	JustCallAPIError,
	JustCallClient,
	build_dialer_url,
	mask_phone_number,
	normalize_e164_phone,
	verify_webhook_signature,
)
from crm.tests import CRMTestCase as FrappeTestCase


def _sign_webhook(secret: str, webhook_url: str, event_type: str, timestamp: str) -> str:
	encoded_url = quote(webhook_url, safe="-_.!~*'()")
	payload = f"{secret}|{encoded_url}|{event_type}|{timestamp}"
	return hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


class TestJustCallIntegration(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		frappe.cache().delete_keys("justcall_webhook_*")
		settings = frappe.get_single("CRM JustCall Settings")
		settings.enabled = 1
		settings.provider_name = "JustCall"
		settings.api_key = "jc_test_key"
		settings.api_secret = "jc_test_secret"
		settings.default_outbound_number = ""
		settings.webhook_url = "https://crm.example.com/api/method/crm.integrations.justcall.api.webhook"
		settings.save(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.local.request = None

	def test_auth_headers_and_secret_never_exposed(self):
		mock_resp = MagicMock(status_code=200)
		mock_resp.json.return_value = {"data": [{"id": "101", "phone_number": "+14155550101"}]}

		with patch("crm.integrations.justcall.client.requests.request", return_value=mock_resp) as req_mock:
			res = test_connection()
			self.assertTrue(res["ok"])
			self.assertEqual(res["connection_status"], "Connected")
			headers = req_mock.call_args.kwargs["headers"]
			self.assertEqual(headers["Authorization"], "jc_test_key:jc_test_secret")

		cfg = check_justcall_configuration()
		self.assertTrue(cfg["has_api_key"])
		self.assertTrue(cfg["has_api_secret"])
		self.assertNotIn("api_secret", cfg)
		self.assertNotIn("jc_test_secret", json.dumps(cfg))

		# Invalid credentials return actionable error
		bad_resp = MagicMock(status_code=401)
		bad_resp.json.return_value = {"message": "Unauthorized"}
		with patch("crm.integrations.justcall.client.requests.request", return_value=bad_resp):
			res_bad = test_connection()
			self.assertFalse(res_bad["ok"])
			self.assertEqual(res_bad["error_code"], "INVALID_CREDENTIALS")

	def test_phone_number_sync_handles_v21_variant_fields(self):
		mock_resp = MagicMock(status_code=200)
		mock_resp.json.return_value = {
			"status": "success",
			"data": {
				"phone_numbers": [
					{
						"id": 9001,
						"justcall_number": "+12025550142",
						"friendly_number": "(202) 555-0142",
						"country": {"code": "US", "name": "United States"},
						"number_type": "local",
						"capabilities": {"call": "Inbound & Outbound"},
					}
				]
			},
		}
		with patch("crm.integrations.justcall.client.requests.request", return_value=mock_resp):
			res = sync_phone_numbers()
			self.assertTrue(res["ok"])
			self.assertEqual(res["synced_count"], 1)
			avail = get_available_numbers()
			self.assertTrue(avail["enabled"])
			synced_row = next((n for n in avail["numbers"] if n["name"] == "9001"), None)
			self.assertIsNotNone(synced_row)
			self.assertEqual(synced_row["phone_number"], "+12025550142")
			self.assertEqual(synced_row["country"], "US")

	def test_phone_number_sync_boolean_and_enabled_call_capabilities(self):
		from crm.integrations.justcall.api import _parse_call_capabilities

		# Boolean values
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": True, "sms": True, "mms": True}}),
			(1, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": False}}),
			(0, 0),
		)

		# Generic string capability values
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Enabled", "sms": "Enabled"}}),
			(1, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Yes", "sms": "Yes", "mms": "No"}}),
			(1, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Disabled"}}),
			(0, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "No"}}),
			(0, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Inactive"}}),
			(0, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": ""}}),
			(0, 0),
		)

		# Directional string capability values
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Inbound Only"}}),
			(1, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Outbound Only"}}),
			(0, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Inbound & Outbound"}}),
			(1, 1),
		)

		# Explicit directional overrides (strings and booleans)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"incoming": "true", "outgoing": "false"}}),
			(1, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"incoming": "disabled", "outgoing": "enabled"}}),
			(0, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": True, "outgoing": False}}),
			(1, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "Enabled", "outbound": "No"}}),
			(1, 0),
		)

		# Numeric values and unknown values
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": 1}}),
			(1, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": 0}}),
			(0, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": {"call": "unrecognized_state"}}),
			(0, 0),
		)

		# List format
		self.assertEqual(
			_parse_call_capabilities({"capabilities": ["call", "sms"]}),
			(1, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": ["inbound", "sms"]}),
			(1, 0),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": ["outbound"]}),
			(0, 1),
		)
		self.assertEqual(
			_parse_call_capabilities({"capabilities": ["sms", "mms"]}),
			(0, 0),
		)

		# Top-level directional fields
		self.assertEqual(
			_parse_call_capabilities({"incoming_calls": "yes", "outgoing_calls": "no"}),
			(1, 0),
		)

		# Missing, empty, and partial capability responses must not assume outbound/inbound
		self.assertEqual(_parse_call_capabilities({}), (0, 0))
		self.assertEqual(_parse_call_capabilities({"capabilities": None}), (0, 0))
		self.assertEqual(_parse_call_capabilities({"capabilities": {}}), (0, 0))
		self.assertEqual(_parse_call_capabilities({"capabilities": {"sms": True}}), (0, 0))
		self.assertEqual(_parse_call_capabilities({"capabilities": {"incoming": True}}), (1, 0))
		self.assertEqual(_parse_call_capabilities({"capabilities": {"outgoing": True}}), (0, 1))
		self.assertEqual(_parse_call_capabilities({"incoming_calls": "yes"}), (1, 0))
		self.assertEqual(_parse_call_capabilities({"outgoing_calls": "yes"}), (0, 1))

	def test_outbound_call_rejects_disabled_and_inbound_only_numbers(self):
		frappe.get_doc(
			{
				"doctype": "CRM JustCall Number",
				"external_id": "jc_in_only",
				"phone_number": "+14155550222",
				"country": "US",
				"number_type": "Local",
				"is_active": 1,
				"supports_incoming": 1,
				"supports_outgoing": 0,
			}
		).insert(ignore_permissions=True)

		res_in_only = initiate_call(to_number="+14155559999", from_number="+14155550222")
		self.assertFalse(res_in_only["ok"])
		self.assertEqual(res_in_only["error_code"], "OUTGOING_NOT_SUPPORTED")

		frappe.get_doc(
			{
				"doctype": "CRM JustCall Number",
				"external_id": "jc_inactive",
				"phone_number": "+14155550333",
				"country": "US",
				"number_type": "Local",
				"is_active": 0,
				"supports_incoming": 1,
				"supports_outgoing": 1,
			}
		).insert(ignore_permissions=True)

		res_inactive = initiate_call(to_number="+14155559999", from_number="+14155550333")
		self.assertFalse(res_inactive["ok"])
		self.assertEqual(res_inactive["error_code"], "NUMBER_DISABLED")

	def test_phone_number_sync_and_capabilities_and_admin_controls(self):
		mock_resp = MagicMock(status_code=200)
		mock_resp.json.return_value = {
			"data": [
				{
					"id": "jc_num_1",
					"phone_number": "+14155550199",
					"justcall_line_name": "US Sales Line",
					"country_code": "US",
					"type": "Local",
					"capabilities": {"incoming": True, "outgoing": True},
				},
				{
					"id": "jc_num_2",
					"phone_number": "+14155550200",
					"justcall_line_name": "Inbound Only",
					"country_code": "US",
					"type": "Toll-Free",
					"capabilities": {"incoming": True, "outgoing": False},
				},
			],
			"next_page_link": None,
		}

		with patch("crm.integrations.justcall.client.requests.request", return_value=mock_resp):
			sync_res = sync_phone_numbers()
			self.assertTrue(sync_res["ok"])
			self.assertEqual(sync_res["synced_count"], 2)

		avail = get_available_numbers()
		self.assertTrue(avail["enabled"])
		self.assertEqual(len(avail["numbers"]), 2)
		self.assertEqual(avail["default_number"], "+14155550199")

		# Disable second number and verify it is hidden from available numbers
		toggle_number_status("jc_num_2", 0)
		avail_after = get_available_numbers()
		self.assertEqual(len(avail_after["numbers"]), 1)

		# Switch default number
		set_default_number("jc_num_1")
		self.assertEqual(
			frappe.db.get_single_value("CRM JustCall Settings", "default_outbound_number"),
			"+14155550199",
		)

		# Non-admin user cannot sync or modify settings
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			sync_phone_numbers()

	def test_dialer_url_generation_and_log_redaction(self):
		self.assertEqual(normalize_e164_phone("+1 (779) 382-2391"), "+17793822391")
		self.assertEqual(normalize_e164_phone("0017793822391"), "+17793822391")
		self.assertEqual(normalize_e164_phone("17793822391"), "+17793822391")
		self.assertEqual(normalize_e164_phone("abc"), "")
		self.assertEqual(normalize_e164_phone("123"), "")

		self.assertEqual(
			build_dialer_url("+1 779-382-2391"),
			"https://app.justcall.io/dialer?numbers=%2B17793822391",
		)
		with self.assertRaises(JustCallAPIError) as ctx:
			build_dialer_url("not-a-phone")
		self.assertEqual(ctx.exception.code, "INVALID_PHONE_NUMBER")

		# Redact phone numbers for logs
		self.assertEqual(mask_phone_number("+17793822391"), "****2391")
		self.assertEqual(mask_phone_number("123"), "****")
		self.assertEqual(mask_phone_number(""), "***")

		# Ensure deprecated POST /v2.1/calls is never called
		client = JustCallClient("jc_test_key", "jc_test_secret")
		with patch("crm.integrations.justcall.client.requests.request") as req_mock:
			with self.assertRaises(JustCallAPIError) as err_ctx:
				client.initiate_call(to_number="+14155559999", from_number="+14155550111")
			self.assertEqual(err_ctx.exception.code, "UNSUPPORTED_ENDPOINT")
			req_mock.assert_not_called()

	def test_provider_selection_and_outgoing_call_initiation(self):
		enabled = is_call_integration_enabled()
		self.assertIn("twilio", enabled["integrations"])
		self.assertIn("justcall", enabled["integrations"])
		self.assertTrue(enabled["integrations"]["justcall"])

		medium = set_default_calling_medium("JustCall")
		self.assertEqual(medium, "JustCall")

		# Create synced number
		frappe.get_doc(
			{
				"doctype": "CRM JustCall Number",
				"external_id": "jc_out_1",
				"phone_number": "+14155550111",
				"country": "US",
				"number_type": "Local",
				"is_active": 1,
				"supports_incoming": 1,
				"supports_outgoing": 1,
			}
		).insert(ignore_permissions=True)

		# Create Lead to verify reference linking
		lead = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"first_name": "Jordan",
				"last_name": "Lee",
				"mobile_no": "+14155559999",
			}
		).insert(ignore_permissions=True)

		# Must NOT invoke HTTP POST /v2.1/calls
		with patch("crm.integrations.justcall.client.requests.request") as req_mock:
			res = initiate_call(
				to_number="+1 (415) 555-9999",
				from_number="+14155550111",
				reference_doctype="CRM Lead",
				reference_docname=lead.name,
			)
			req_mock.assert_not_called()

		self.assertTrue(res["ok"])
		self.assertEqual(res["provider"], "JustCall")
		self.assertEqual(res["mode"], "dialer_url")
		self.assertEqual(res["status"], "Initiated")
		self.assertEqual(res["dialer_url"], "https://app.justcall.io/dialer?numbers=%2B14155559999")
		self.assertEqual(res["reference_doctype"], "CRM Lead")
		self.assertEqual(res["reference_docname"], lead.name)

		log = frappe.get_doc("CRM Call Log", res["call_id"])
		self.assertEqual(log.telephony_medium, "JustCall")
		self.assertEqual(log.type, "Outgoing")
		self.assertEqual(log.status, "Initiated")
		self.assertEqual(getattr(log, "from"), "+14155550111")
		self.assertEqual(log.to, "+14155559999")
		self.assertEqual(log.business_number, "+14155550111")
		self.assertEqual(log.reference_doctype, "CRM Lead")
		self.assertEqual(log.reference_docname, lead.name)

		# Invalid phone number is rejected without HTTP call
		with patch("crm.integrations.justcall.client.requests.request") as req_mock:
			res_invalid = initiate_call(to_number="invalid", from_number="+14155550111")
			req_mock.assert_not_called()
		self.assertFalse(res_invalid["ok"])
		self.assertEqual(res_invalid["error_code"], "INVALID_PHONE_NUMBER")

	def test_webhook_signature_verification_dedup_incoming_and_out_of_order(self):
		webhook_url = "https://crm.example.com/api/method/crm.integrations.justcall.api.webhook"
		ts = "1733300000"
		event = "call.incoming"
		sig = _sign_webhook("jc_test_secret", webhook_url, event, ts)
		self.assertTrue(verify_webhook_signature("jc_test_secret", webhook_url, event, ts, sig))
		self.assertFalse(verify_webhook_signature("jc_test_secret", webhook_url, event, ts, "bad_sig"))

		# Reject unverified webhook
		mock_req = MagicMock()
		mock_req.is_json = True
		mock_req.headers = {"x-justcall-signature": "invalid", "x-justcall-request-timestamp": ts}
		mock_req.get_json.return_value = {
			"request_id": "req_bad_1",
			"webhook_url": webhook_url,
			"type": "call.incoming",
			"data": {"call_sid": "JC_INC_1"},
		}
		frappe.local.request = mock_req
		bad_res = webhook()
		self.assertEqual(bad_res["status"], "error")

		# Create a Lead with matching phone to test CRM matching on incoming call
		lead = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"first_name": "Alex",
				"last_name": "Morgan",
				"mobile_no": "+14155553333",
			}
		).insert(ignore_permissions=True)

		# Valid incoming call webhook
		mock_req.headers = {"x-justcall-signature": sig, "x-justcall-request-timestamp": ts}
		mock_req.get_json.return_value = {
			"request_id": "req_inc_1",
			"webhook_url": webhook_url,
			"type": "call.incoming",
			"data": {
				"call_sid": "JC_INC_1",
				"contact_number": "+14155553333",
				"justcall_number": "+14155550111",
				"direction": "Incoming",
			},
		}
		inc_res = webhook()
		self.assertEqual(inc_res["status"], "ok")
		self.assertEqual(inc_res["call_status"], "Ringing")

		log = frappe.get_doc("CRM Call Log", "JC_INC_1")
		self.assertEqual(log.telephony_medium, "JustCall")
		self.assertEqual(log.type, "Incoming")
		self.assertEqual(log.reference_doctype, "CRM Lead")
		self.assertEqual(log.reference_docname, lead.name)

		# Duplicate request_id ignored
		dup_res = webhook()
		self.assertEqual(dup_res["status"], "duplicate_ignored")

		# Completed webhook updates call log
		sig_comp = _sign_webhook("jc_test_secret", webhook_url, "call.completed", ts)
		mock_req.headers = {"x-justcall-signature": sig_comp, "x-justcall-request-timestamp": ts}
		mock_req.get_json.return_value = {
			"request_id": "req_comp_1",
			"webhook_url": webhook_url,
			"type": "call.completed",
			"data": {
				"call_sid": "JC_INC_1",
				"contact_number": "+14155553333",
				"justcall_number": "+14155550111",
				"direction": "Incoming",
				"duration": 95,
				"recording": "https://recordings.justcall.io/rec1.mp3",
				"call_info": {"direction": "Incoming", "type": "Answered", "disposition": "Completed"},
			},
		}
		comp_res = webhook()
		self.assertEqual(comp_res["call_status"], "Completed")
		log.reload()
		self.assertEqual(log.status, "Completed")
		self.assertEqual(int(log.duration), 95)
		self.assertEqual(log.recording_url, "https://recordings.justcall.io/rec1.mp3")

		# Out-of-order stale Ringing event must NOT downgrade Completed status
		sig_stale = _sign_webhook("jc_test_secret", webhook_url, "call.incoming", ts)
		mock_req.headers = {"x-justcall-signature": sig_stale, "x-justcall-request-timestamp": ts}
		mock_req.get_json.return_value = {
			"request_id": "req_stale_1",
			"webhook_url": webhook_url,
			"type": "call.incoming",
			"data": {
				"call_sid": "JC_INC_1",
				"contact_number": "+14155553333",
				"justcall_number": "+14155550111",
				"direction": "Incoming",
			},
		}
		stale_res = webhook()
		self.assertEqual(stale_res["call_status"], "Completed")
