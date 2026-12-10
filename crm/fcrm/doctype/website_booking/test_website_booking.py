# Copyright (c) 2026, Smrikaam and Contributors
# See license.txt

import email
from email.header import decode_header, make_header
from unittest.mock import patch

import frappe

from crm.api.booking_hub import (
	NOTIFICATION_RECIPIENT,
	NOTIFICATION_RECIPIENTS,
	NOTIFICATION_SUBJECT,
	create_booking,
	send_booking_email_notification,
	submit_talent_enquiry,
)
from crm.tests import CRMTestCase as FrappeTestCase


class TestWebsiteBooking(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		if frappe.db.exists("Website Booking Source", "src_smrikaam"):
			source = frappe.get_doc("Website Booking Source", "src_smrikaam")
		else:
			existing = frappe.get_all("Website Booking Source", limit=1)
			if existing:
				source = frappe.get_doc("Website Booking Source", existing[0].name)
			else:
				source = frappe.new_doc("Website Booking Source")
				source.source_id = "src_smrikaam_test"
				source.source_name = "Smrikaam"
				source.domain = "test-smrikaam.com"
				source.is_active = 1
				source.insert(ignore_permissions=True)

		api_key, raw_secret = source.generate_credentials()
		source.is_active = 1
		source.save(ignore_permissions=True)
		self.source = source
		self.raw_secret = raw_secret
		# Clear memory cache
		frappe.cache().delete_keys("booking_email_notif_*")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_booking_creation_enqueues_email_notification(self):
		"""Test that creating a booking via create_booking API enqueues an email to both smrikaam@gmail.com and sam.walker@smrikaam.com with all details."""
		booking_ref = f"BK-TEST-{frappe.generate_hash(length=8).upper()}"
		res = create_booking(
			source_id=self.source.name,
			api_key=self.source.api_key,
			api_secret=self.raw_secret,
			booking_reference=booking_ref,
			customer_name="Aditya Sharma",
			email="aditya@example.com",
			phone="+91 98765 43210",
			company_name="Apex Global Technologies",
			appointment_date="2026-12-10",
			appointment_time="03:30 PM",
			timezone="Asia/Kolkata",
			interested_service="AI & Full-stack Engineering",
			message="Looking to discuss dedicated engineering team for CRM integration.",
			page_url="https://smrikaam.com/book-call",
		)

		self.assertEqual(res.get("status"), "success")
		booking_id = res.get("booking_id")
		self.assertTrue(frappe.db.exists("Website Booking", booking_id))

		# Verify Email Queue records: single Email Queue job with both recipients
		queue_records = frappe.db.sql(
			"""
			SELECT eq.name, eq.message, eqr.recipient
			FROM `tabEmail Queue` eq
			JOIN `tabEmail Queue Recipient` eqr ON eqr.parent = eq.name
			WHERE eq.reference_doctype = 'Website Booking'
			  AND eq.reference_name = %s
			""",
			(booking_id,),
			as_dict=True,
		)

		self.assertEqual(len(queue_records), 2)
		eq_names = {r["name"] for r in queue_records}
		self.assertEqual(len(eq_names), 1)  # Sent in a single Email Queue job

		recipients = {r["recipient"] for r in queue_records}
		self.assertEqual(recipients, {"smrikaam@gmail.com", "sam.walker@smrikaam.com"})

		# Verify all required booking details are present in the email content
		msg = queue_records[0]["message"]
		msg_obj = email.message_from_string(msg)
		decoded_subject = str(make_header(decode_header(msg_obj["Subject"])))
		self.assertEqual(decoded_subject, NOTIFICATION_SUBJECT)
		self.assertIn("Aditya Sharma", msg)
		self.assertIn("aditya@example.com", msg)
		self.assertIn("+91 98765 43210", msg)
		self.assertIn("Apex Global Technologies", msg)
		self.assertIn("03:30 PM", msg)
		self.assertIn("Asia/Kolkata", msg)
		self.assertIn("AI & Full-stack Engineering", msg)
		self.assertIn("Looking to discuss dedicated engineering team for CRM integration.", msg)
		self.assertIn(booking_ref, msg)

	def test_duplicate_email_prevention(self):
		"""Test that multiple calls for the same booking do not produce duplicate email queue records."""
		booking_ref = f"BK-TEST-DUP-{frappe.generate_hash(length=8).upper()}"
		res = create_booking(
			source_id=self.source.name,
			api_key=self.source.api_key,
			api_secret=self.raw_secret,
			booking_reference=booking_ref,
			customer_name="Priya Patel",
			email="priya@example.com",
			phone="+91 91234 56789",
			appointment_date="2026-12-15",
			appointment_time="11:00 AM",
			message="Introductory call.",
		)
		self.assertEqual(res.get("status"), "success")
		booking_id = res.get("booking_id")
		booking_doc = frappe.get_doc("Website Booking", booking_id)

		# Explicitly trigger send_booking_email_notification a second and third time
		send_booking_email_notification(booking_doc, self.source)
		send_booking_email_notification(booking_doc, self.source)

		# Verify only 1 email queue job exists for this booking
		eq_count = frappe.db.sql(
			"""
			SELECT COUNT(DISTINCT eq.name) FROM `tabEmail Queue` eq
			WHERE eq.reference_doctype = 'Website Booking'
			  AND eq.reference_name = %s
			""",
			(booking_id,),
		)[0][0]

		self.assertEqual(eq_count, 1)

		# Verify exactly 2 recipient entries exist (one for each recipient)
		recipient_count = frappe.db.sql(
			"""
			SELECT COUNT(*) FROM `tabEmail Queue` eq
			JOIN `tabEmail Queue Recipient` eqr ON eqr.parent = eq.name
			WHERE eq.reference_doctype = 'Website Booking'
			  AND eq.reference_name = %s
			""",
			(booking_id,),
		)[0][0]

		self.assertEqual(recipient_count, 2)

	def test_email_failure_does_not_break_booking_creation(self):
		"""Test that SMTP or email exceptions do not abort booking creation, and an error is logged."""
		booking_ref = f"BK-TEST-FAIL-{frappe.generate_hash(length=8).upper()}"

		with patch("frappe.sendmail", side_effect=Exception("Simulated SMTP Server Down")):
			res = create_booking(
				source_id=self.source.name,
				api_key=self.source.api_key,
				api_secret=self.raw_secret,
				booking_reference=booking_ref,
				customer_name="Rohan Verma",
				email="rohan@example.com",
				phone="+91 99887 76655",
				appointment_date="2026-12-18",
				appointment_time="04:00 PM",
				message="Discuss partnership.",
			)

		# Booking must still succeed
		self.assertEqual(res.get("status"), "success")
		booking_id = res.get("booking_id")
		self.assertTrue(frappe.db.exists("Website Booking", booking_id))

		# Booking record exists with correct details
		doc = frappe.get_doc("Website Booking", booking_id)
		self.assertEqual(doc.customer_name, "Rohan Verma")
		self.assertEqual(doc.booking_status, "New")

		# Error log was created
		error_logs = frappe.get_all(
			"Error Log",
			filters={"method": ["like", "%Booking notification email failed%"]},
			fields=["name", "method"],
		)
		self.assertGreaterEqual(len(error_logs), 1)

	def test_booking_creation_via_doc_insert_enqueues_email(self):
		"""Test that creating a Website Booking document directly (Desk / script) also triggers email notification."""
		booking_ref = f"BK-DOC-{frappe.generate_hash(length=8).upper()}"
		doc = frappe.get_doc(
			{
				"doctype": "Website Booking",
				"booking_reference": booking_ref,
				"source": self.source.name,
				"customer_name": "Meera Nair",
				"email": "meera@example.com",
				"phone": "+91 88776 65544",
				"company_name": "Nair Systems",
				"appointment_date": "2026-12-20",
				"appointment_time=": "01:00 PM",
				"appointment_time": "01:00 PM",
				"message": "Consulting consultation.",
			}
		).insert(ignore_permissions=True)

		queue_records = frappe.db.sql(
			"""
			SELECT eq.name, eqr.recipient FROM `tabEmail Queue` eq
			JOIN `tabEmail Queue Recipient` eqr ON eqr.parent = eq.name
			WHERE eq.reference_doctype = 'Website Booking'
			  AND eq.reference_name = %s
			""",
			(doc.name,),
			as_dict=True,
		)

		self.assertEqual(len(queue_records), 2)
		eq_names = {r["name"] for r in queue_records}
		self.assertEqual(len(eq_names), 1)

		recipients = {r["recipient"] for r in queue_records}
		self.assertEqual(recipients, {"smrikaam@gmail.com", "sam.walker@smrikaam.com"})

	def _ensure_source(self, source_id, source_name, domain):
		if frappe.db.exists("Website Booking Source", source_id):
			frappe.db.set_value(
				"Website Booking Source",
				source_id,
				{"source_name": source_name, "domain": domain, "is_active": 1},
				update_modified=False,
			)
			return frappe.get_doc("Website Booking Source", source_id)
		doc = frappe.new_doc("Website Booking Source")
		doc.source_id = source_id
		doc.source_name = source_name
		doc.domain = domain
		doc.is_active = 1
		doc.generate_credentials()
		doc.insert(ignore_permissions=True)
		return doc

	def test_workforce_smrikaam_com_accepted_and_explicit_source_preserved(self):
		"""https://smrikaam.com is accepted for src_smrikaam_workforce and preserves explicit source_id."""
		self._ensure_source("src_smrikaam_workforce", "Smrikaam Workforce", "smrikaamworkforce.com")
		self._ensure_source("src_smrikaam", "Smrikaam", "smrikaam.com")
		frappe.cache().delete_keys("booking_dedup_*")
		frappe.cache().delete_keys("rate_limit_booking_*")

		res = submit_talent_enquiry(
			source_id="src_smrikaam_workforce",
			request_domain="https://smrikaam.com",
			source_website="https://smrikaam.com/workforce",
			customer_name="Kiran Rao",
			company_name="Rao Tech",
			email=f"kiran.{frappe.generate_hash(length=6)}@example.com",
			phone="+91 9876543211",
			hiring_requirement="Contract Staffing",
		)
		self.assertEqual(res.get("status"), "success")
		self.assertEqual(res.get("submission_type"), "Talent Shortlist Enquiry")
		doc = frappe.get_doc("Website Booking", res["booking_id"])
		self.assertEqual(doc.source, "src_smrikaam_workforce")

		# Even without explicit source_id, Talent Shortlist from smrikaam.com maps to src_smrikaam_workforce
		res_auto = submit_talent_enquiry(
			request_domain="https://smrikaam.com",
			source_website="https://smrikaam.com/workforce",
			customer_name="Meena Iyer",
			company_name="Iyer Labs",
			email=f"meena.{frappe.generate_hash(length=6)}@example.com",
			phone="+91 9876543212",
			hiring_requirement="Full-time",
		)
		self.assertEqual(res_auto.get("status"), "success")
		doc_auto = frappe.get_doc("Website Booking", res_auto["booking_id"])
		self.assertEqual(doc_auto.source, "src_smrikaam_workforce")

	def test_workforce_unrelated_domain_rejected_and_smrikaam_mapping_preserved(self):
		"""Unrelated domains remain rejected and Book a Call on smrikaam.com still maps to src_smrikaam."""
		self._ensure_source("src_smrikaam_workforce", "Smrikaam Workforce", "smrikaamworkforce.com")
		self._ensure_source("src_smrikaam", "Smrikaam", "smrikaam.com")
		self._ensure_source("src_bitxhift", "BitXhift", "bitxhift.com")
		frappe.cache().delete_keys("booking_dedup_*")
		frappe.cache().delete_keys("rate_limit_booking_*")

		# Unrelated domain rejected for src_smrikaam_workforce
		res_bad_wf = submit_talent_enquiry(
			source_id="src_smrikaam_workforce",
			request_domain="https://untrusted-site.example",
			customer_name="Bad Actor",
			company_name="Evil Corp",
			email="bad@example.com",
			phone="+91 9000000001",
		)
		self.assertEqual(res_bad_wf.get("status"), "error")
		self.assertEqual(res_bad_wf.get("error_code"), "DOMAIN_MISMATCH")

		# smrikaam.com is NOT accepted for unrelated sources like src_bitxhift
		res_bad_bx = create_booking(
			source_id="src_bitxhift",
			request_domain="https://smrikaam.com",
			customer_name="Cross Origin",
			email="cross@example.com",
			phone="+91 9000000002",
			appointment_date="2026-12-22",
			appointment_time="10:00 AM",
		)
		self.assertEqual(res_bad_bx.get("status"), "error")
		self.assertEqual(res_bad_bx.get("error_code"), "DOMAIN_MISMATCH")

		# Existing Smrikaam Book a Call source mapping remains unchanged
		res_smrikaam = create_booking(
			request_domain="https://smrikaam.com",
			source_website="https://smrikaam.com/",
			customer_name="Arjun Das",
			email=f"arjun.{frappe.generate_hash(length=6)}@example.com",
			phone="+91 9876543213",
			appointment_date="2026-12-23",
			appointment_time="02:00 PM",
		)
		self.assertEqual(res_smrikaam.get("status"), "success")
		self.assertEqual(res_smrikaam.get("submission_type"), "Book a Call")
		doc_smrikaam = frappe.get_doc("Website Booking", res_smrikaam["booking_id"])
		self.assertEqual(doc_smrikaam.source, "src_smrikaam")

	def test_calendar_appointments_date_filter_bulk_status_and_delete(self):
		"""Calendar counts, date filtering, bulk status update, and delete use live DB records."""
		from crm.api.booking_hub import (
			bulk_update_booking_status,
			delete_bookings,
			get_booking_hub_settings,
			get_bookings,
			get_calendar_appointments,
			save_booking_hub_settings,
		)

		self._ensure_source("src_smrikaam", "Smrikaam", "smrikaam.com")
		frappe.set_user("Administrator")
		prev_settings = get_booking_hub_settings()
		save_booking_hub_settings(
			{"delete_bookings": "Administrator Only", "delete_behavior": "Permanent Delete"}
		)
		frappe.cache().delete_keys("booking_dedup_*")
		frappe.cache().delete_keys("rate_limit_booking_*")

		try:
			target_date = "2027-03-15"
			cal_before = get_calendar_appointments(month="2027-03", timezone="Asia/Kolkata")
			baseline = cal_before["dates"].get(target_date, 0)

			r1 = create_booking(
				source_id="src_smrikaam",
				request_domain="https://smrikaam.com",
				customer_name="Calendar User One",
				email=f"cal1.{frappe.generate_hash(length=6)}@example.com",
				phone="+91 9876500001",
				appointment_date=target_date,
				appointment_time="10:00 AM",
			)
			r2 = create_booking(
				source_id="src_smrikaam",
				request_domain="https://smrikaam.com",
				customer_name="Calendar User Two",
				email=f"cal2.{frappe.generate_hash(length=6)}@example.com",
				phone="+91 9876500002",
				appointment_date=target_date,
				appointment_time="03:00 PM",
			)
			b1, b2 = r1["booking_id"], r2["booking_id"]

			cal = get_calendar_appointments(month="2027-03", timezone="Asia/Kolkata")
			self.assertEqual(cal["dates"].get(target_date), baseline + 2)
			self.assertNotIn("2027-03-16", cal["dates"])

			filtered = get_bookings(
				submission_type="all",
				appointment_date=target_date,
				timezone="Asia/Kolkata",
				page_length=50,
			)
			returned_ids = {b["name"] for b in filtered["bookings"]}
			self.assertIn(b1, returned_ids)
			self.assertIn(b2, returned_ids)

			bulk_res = bulk_update_booking_status([b1, b2], "Confirmed")
			self.assertEqual(bulk_res.get("updated_count"), 2)
			self.assertEqual(frappe.db.get_value("Website Booking", b1, "booking_status"), "Confirmed")

			del_res = delete_bookings([b1])
			self.assertEqual(del_res.get("deleted_count"), 1)
			self.assertEqual(del_res.get("mode"), "permanent_delete")
			cal_after = get_calendar_appointments(month="2027-03", timezone="Asia/Kolkata")
			self.assertEqual(cal_after["dates"].get(target_date), baseline + 1)
			delete_bookings([b2])
		finally:
			save_booking_hub_settings(prev_settings)

	def _ensure_test_user(self, email: str, role: str):
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": role,
					"send_welcome_email": 0,
					"roles": [{"role": role}],
				}
			)
			user.insert(ignore_permissions=True)
		return email

	def test_booking_hub_security_and_authorization_policies(self):
		"""Enforce Administrator-only deletion, Soft Delete, bulk status policy, and settings checks."""
		from crm.api.booking_hub import (
			bulk_update_booking_status,
			delete_bookings,
			get_booking_hub_settings,
			save_booking_hub_settings,
		)

		self._ensure_source("src_smrikaam", "Smrikaam", "smrikaam.com")
		frappe.set_user("Administrator")
		prev_settings = get_booking_hub_settings()
		sales_mgr = self._ensure_test_user(
			f"bh_mgr_{frappe.generate_hash(length=5)}@example.com", "Sales Manager"
		)
		sales_usr = self._ensure_test_user(
			f"bh_usr_{frappe.generate_hash(length=5)}@example.com", "Sales User"
		)

		frappe.cache().delete_keys("booking_dedup_*")
		frappe.cache().delete_keys("rate_limit_booking_*")
		r = create_booking(
			source_id="src_smrikaam",
			request_domain="https://smrikaam.com",
			customer_name="Security Test User",
			email=f"sec.{frappe.generate_hash(length=6)}@example.com",
			phone="+91 9876500099",
			appointment_date="2027-04-10",
			appointment_time="11:00 AM",
		)
		bid = r["booking_id"]

		try:
			save_booking_hub_settings(
				{
					"view_bookings": "All CRM Users",
					"manage_bookings": "Manager & Administrator",
					"delete_bookings": "Administrator Only",
					"delete_behavior": "Soft Delete",
				}
			)

			# Sales User cannot bulk-update when manage_bookings is Manager & Administrator
			frappe.set_user(sales_usr)
			with self.assertRaises(frappe.PermissionError):
				bulk_update_booking_status([bid], "Confirmed")

			# Sales Manager CAN bulk-update, but invalid status is rejected
			frappe.set_user(sales_mgr)
			res_ok = bulk_update_booking_status([bid], "Confirmed")
			self.assertEqual(res_ok.get("updated_count"), 1)
			with self.assertRaises(frappe.ValidationError):
				bulk_update_booking_status([bid], "InvalidStatus")

			# Sales Manager CANNOT delete under Administrator Only
			with self.assertRaises(frappe.PermissionError):
				delete_bookings([bid])

			# Sales Manager CANNOT alter admin-only permission/deletion policies
			with self.assertRaises(frappe.PermissionError):
				save_booking_hub_settings({"delete_bookings": "Manager & Administrator"})

			# Administrator Soft Delete never permanently deletes record
			frappe.set_user("Administrator")
			soft_res = delete_bookings([bid])
			self.assertEqual(soft_res.get("mode"), "soft_delete")
			self.assertTrue(frappe.db.exists("Website Booking", bid))
			self.assertEqual(frappe.db.get_value("Website Booking", bid, "booking_status"), "Cancelled")

			# Administrator Permanent Delete removes record
			save_booking_hub_settings({"delete_behavior": "Permanent Delete"})
			perm_res = delete_bookings([bid])
			self.assertEqual(perm_res.get("mode"), "permanent_delete")
			self.assertFalse(frappe.db.exists("Website Booking", bid))
		finally:
			frappe.set_user("Administrator")
			if frappe.db.exists("Website Booking", bid):
				if frappe.db.table_exists("Website Booking Activity"):
					frappe.db.delete("Website Booking Activity", {"booking": bid})
				if frappe.db.table_exists("CRM Notification"):
					frappe.db.delete(
						"CRM Notification",
						{"reference_doctype": "Website Booking", "reference_name": bid},
					)
				frappe.delete_doc("Website Booking", bid)
			save_booking_hub_settings(prev_settings)
