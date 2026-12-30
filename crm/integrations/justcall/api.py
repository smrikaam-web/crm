# Copyright (c) 2026, Smrikaam and contributors
# For license information, please see license.txt

import json

import frappe
from crm.integrations.api import get_contact_by_phone_number
from crm.integrations.justcall.client import (
	JustCallAPIError,
	JustCallClient,
	build_dialer_url,
	mask_phone_number,
	normalize_e164_phone,
	verify_webhook_signature,
)
from frappe import _
from frappe.utils import get_datetime, now_datetime

STATUS_MAP = {
	"initiated": "Initiated",
	"queued": "Queued",
	"ringing": "Ringing",
	"in-progress": "In Progress",
	"in_progress": "In Progress",
	"answered": "In Progress",
	"completed": "Completed",
	"failed": "Failed",
	"busy": "Busy",
	"no-answer": "No Answer",
	"no_answer": "No Answer",
	"missed": "No Answer",
	"voicemail": "No Answer",
	"canceled": "Canceled",
	"cancelled": "Canceled",
}

EVENT_STATUS_MAP = {
	"call.initiated": "Initiated",
	"call.incoming": "Ringing",
	"call.answered": "In Progress",
	"call.completed": "Completed",
	"call.missed": "No Answer",
	"call.voicemail": "No Answer",
}

STATUS_RANK = {
	"Initiated": 1,
	"Queued": 1,
	"Ringing": 2,
	"In Progress": 3,
	"Completed": 4,
	"Failed": 4,
	"Busy": 4,
	"No Answer": 4,
	"Canceled": 4,
}


def _resolve_matched_reference(phone_number: str) -> tuple[str | None, str | None, dict | None]:
	"""Resolve CRM Lead/Contact/Deal reference from get_contact_by_phone_number()."""
	if not phone_number:
		return None, None, None
	matched = get_contact_by_phone_number(phone_number)
	if not isinstance(matched, dict) or not matched.get("name"):
		return None, None, None

	ref_doctype = matched.get("doctype")
	if not ref_doctype:
		if matched.get("lead"):
			ref_doctype = "CRM Lead"
		elif matched.get("contact"):
			ref_doctype = "Contact"
		elif matched.get("deal"):
			ref_doctype = "CRM Deal"

	if not ref_doctype:
		return None, None, None

	normalized = dict(matched)
	normalized["doctype"] = ref_doctype
	return ref_doctype, matched["name"], normalized


def _require_admin():
	if frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	if (
		"System Manager" not in frappe.get_roles(frappe.session.user)
		and frappe.session.user != "Administrator"
	):
		frappe.throw(_("Only System Managers can manage JustCall configuration."), frappe.PermissionError)


def _require_crm_user():
	if not frappe.session.user or frappe.session.user == "Guest":
		frappe.throw(_("Authentication required."), frappe.PermissionError)
	if not frappe.has_permission("CRM Call Log", "read"):
		frappe.throw(_("Not permitted to access JustCall calling."), frappe.PermissionError)


@frappe.whitelist()
def is_enabled():
	return bool(frappe.db.get_single_value("CRM JustCall Settings", "enabled"))


@frappe.whitelist()
def check_justcall_configuration():
	"""Return safe JustCall configuration status (never exposes API secrets)."""
	_require_crm_user()
	settings = frappe.get_single("CRM JustCall Settings")
	has_secret = bool(settings.get_password("api_secret", raise_exception=False))
	active_numbers = frappe.db.count("CRM JustCall Number", {"is_active": 1})
	is_admin = (
		"System Manager" in frappe.get_roles(frappe.session.user) or frappe.session.user == "Administrator"
	)

	return {
		"enabled": bool(settings.enabled),
		"provider_name": settings.provider_name or "JustCall",
		"has_api_key": bool(settings.api_key),
		"has_api_secret": has_secret,
		"account_identifier": settings.account_identifier or "",
		"default_outbound_number": settings.default_outbound_number or "",
		"connection_status": settings.connection_status or "Not Connected",
		"last_successful_test": settings.last_successful_test,
		"webhook_url": settings.webhook_url
		or frappe.utils.get_url("/api/method/crm.integrations.justcall.api.webhook"),
		"webhook_status": settings.webhook_status or "Not Configured",
		"active_numbers_count": active_numbers,
		"is_configured": bool(settings.enabled and settings.api_key and has_secret),
		"can_manage": is_admin,
	}


@frappe.whitelist()
def test_connection():
	"""Verify JustCall API credentials against live JustCall v2.1 API."""
	_require_admin()
	settings = frappe.get_single("CRM JustCall Settings")
	try:
		client = JustCallClient.from_settings(require_enabled=False)
		numbers = client.test_connection()
		settings.connection_status = "Connected"
		settings.last_successful_test = now_datetime()
		settings.save(ignore_permissions=True)
		return {
			"ok": True,
			"connection_status": "Connected",
			"numbers_found": len(numbers),
			"message": _("JustCall connection verified successfully."),
		}
	except JustCallAPIError as exc:
		settings.connection_status = "Failed"
		settings.save(ignore_permissions=True)
		return {
			"ok": False,
			"connection_status": "Failed",
			"error_code": exc.code,
			"message": str(exc),
		}


def _capability_enabled(value, direction: str) -> bool:
	"""Safely interpret JustCall capability values for a call direction."""
	if isinstance(value, bool):
		return value
	if isinstance(value, (int, float)):
		return value != 0
	if value is None:
		return False

	text = str(value).strip().lower()
	if text in ("true", "1", "yes", "enabled", "active", "on", "both", "call", "voice"):
		return True
	if text in ("false", "0", "no", "none", "disabled", "inactive", "off", ""):
		return False

	has_in = "inbound" in text or "incoming" in text
	has_out = "outbound" in text or "outgoing" in text
	if has_in or has_out:
		return has_in if direction == "incoming" else has_out

	frappe.logger("justcall").warning(
		"Unrecognized JustCall capability value %r for direction %s", value, direction
	)
	return False


def _parse_call_capabilities(item: dict) -> tuple[int, int]:
	"""Derive (supports_incoming, supports_outgoing) from a JustCall phone number payload."""
	raw_caps = item.get("capabilities")
	caps = raw_caps if isinstance(raw_caps, dict) else {}

	default_in = False
	default_out = False

	if isinstance(raw_caps, list):
		lowered = [str(c).strip().lower() for c in raw_caps]
		has_in = any("inbound" in c or "incoming" in c for c in lowered)
		has_out = any("outbound" in c or "outgoing" in c for c in lowered)
		if has_in or has_out:
			default_in = has_in
			default_out = has_out
		else:
			has_call = any(c in ("call", "voice", "both") for c in lowered)
			default_in = has_call
			default_out = has_call
	elif "call" in caps or "voice" in caps:
		raw_call = caps.get("call") if "call" in caps else caps.get("voice")
		default_in = _capability_enabled(raw_call, "incoming")
		default_out = _capability_enabled(raw_call, "outgoing")

	in_val = caps.get(
		"incoming",
		caps.get("inbound", item.get("incoming_calls", item.get("inbound", default_in))),
	)
	out_val = caps.get(
		"outgoing",
		caps.get("outbound", item.get("outgoing_calls", item.get("outbound", default_out))),
	)

	return (
		int(_capability_enabled(in_val, "incoming")),
		int(_capability_enabled(out_val, "outgoing")),
	)


@frappe.whitelist()
def sync_phone_numbers():
	"""Synchronize phone numbers from JustCall v2.1 API into CRM JustCall Number."""
	_require_admin()
	settings = frappe.get_single("CRM JustCall Settings")
	try:
		client = JustCallClient.from_settings(require_enabled=False)
		remote_numbers = client.list_phone_numbers()
	except JustCallAPIError as exc:
		settings.connection_status = "Failed"
		settings.save(ignore_permissions=True)
		frappe.throw(str(exc), title=_("JustCall Sync Failed"))

	synced_count = 0
	default_number = settings.default_outbound_number or ""

	for item in remote_numbers:
		if not isinstance(item, dict):
			continue
		phone = str(
			item.get("phone_number")
			or item.get("justcall_number")
			or item.get("number")
			or item.get("friendly_number")
			or ""
		).strip()
		ext_id = str(item.get("id") or phone).strip()
		if not ext_id or not phone:
			continue

		supports_in, supports_out = _parse_call_capabilities(item)
		raw_country = item.get("country_code") or item.get("country") or ""
		if isinstance(raw_country, dict):
			raw_country = raw_country.get("code") or raw_country.get("name") or ""
		country = str(raw_country).strip()
		num_type = str(item.get("type") or item.get("number_type") or "Local").strip()
		line_name = str(
			item.get("justcall_line_name") or item.get("friendly_name") or item.get("friendly_number") or ""
		).strip()

		if not supports_out:
			frappe.logger("justcall").warning(
				"Synced JustCall number %s (%s) with supports_outgoing=0 (supports_incoming=%s, capabilities=%r)",
				mask_phone_number(phone),
				ext_id,
				supports_in,
				item.get("capabilities"),
			)

		if frappe.db.exists("CRM JustCall Number", ext_id):
			doc = frappe.get_doc("CRM JustCall Number", ext_id)
		else:
			doc = frappe.new_doc("CRM JustCall Number")
			doc.external_id = ext_id
			doc.is_active = 1

		doc.phone_number = phone
		doc.friendly_name = line_name
		doc.country = country
		doc.number_type = num_type
		doc.provider = "JustCall"
		doc.supports_incoming = supports_in
		doc.supports_outgoing = supports_out
		doc.last_synced_on = now_datetime()
		if default_number and phone == default_number:
			doc.is_default = 1
		doc.save(ignore_permissions=True)
		synced_count += 1

	# Auto-pick first active outgoing-capable number if no default is set yet
	if not default_number and synced_count > 0:
		first_num = frappe.db.get_value(
			"CRM JustCall Number",
			{"is_active": 1, "supports_outgoing": 1},
			"phone_number",
		)
		if first_num:
			settings.default_outbound_number = first_num
			frappe.db.set_value("CRM JustCall Number", {"phone_number": first_num}, "is_default", 1)

	settings.connection_status = "Connected"
	settings.last_successful_test = now_datetime()
	settings.save(ignore_permissions=True)

	return {
		"ok": True,
		"synced_count": synced_count,
		"numbers": get_all_numbers(),
	}


@frappe.whitelist()
def get_all_numbers():
	"""Admin list of all synced JustCall numbers (including inactive)."""
	_require_admin()
	return frappe.get_all(
		"CRM JustCall Number",
		fields=[
			"name",
			"external_id",
			"phone_number",
			"friendly_name",
			"country",
			"number_type",
			"provider",
			"is_active",
			"is_default",
			"supports_incoming",
			"supports_outgoing",
			"last_synced_on",
		],
		order_by="is_default desc, creation asc",
	)


@frappe.whitelist()
def get_available_numbers():
	"""Return active JustCall numbers usable by logged-in CRM users."""
	_require_crm_user()
	if not is_enabled():
		return {"enabled": False, "numbers": [], "default_number": ""}

	numbers = frappe.get_all(
		"CRM JustCall Number",
		filters={"is_active": 1},
		fields=[
			"name",
			"phone_number",
			"friendly_name",
			"country",
			"number_type",
			"provider",
			"is_default",
			"supports_incoming",
			"supports_outgoing",
		],
		order_by="is_default desc, creation asc",
	)
	default_num = frappe.db.get_single_value("CRM JustCall Settings", "default_outbound_number") or ""
	if not default_num and numbers:
		default_num = numbers[0]["phone_number"]
	return {
		"enabled": True,
		"numbers": numbers,
		"default_number": default_num,
	}


@frappe.whitelist()
def set_default_number(number_name: str):
	"""Set default outbound JustCall phone number (Admin only)."""
	_require_admin()
	if not frappe.db.exists("CRM JustCall Number", number_name):
		frappe.throw(_("JustCall number not found."), frappe.DoesNotExistError)

	frappe.db.sql("UPDATE `tabCRM JustCall Number` SET is_default = 0")
	doc = frappe.get_doc("CRM JustCall Number", number_name)
	doc.is_default = 1
	doc.is_active = 1
	doc.save(ignore_permissions=True)

	settings = frappe.get_single("CRM JustCall Settings")
	settings.default_outbound_number = doc.phone_number
	settings.save(ignore_permissions=True)
	return {"ok": True, "default_outbound_number": doc.phone_number}


@frappe.whitelist()
def toggle_number_status(number_name: str, is_active: int | bool):
	"""Enable or disable a JustCall phone number for CRM users (Admin only)."""
	_require_admin()
	if not frappe.db.exists("CRM JustCall Number", number_name):
		frappe.throw(_("JustCall number not found."), frappe.DoesNotExistError)

	doc = frappe.get_doc("CRM JustCall Number", number_name)
	doc.is_active = 1 if frappe.utils.cint(is_active) else 0
	doc.save(ignore_permissions=True)
	return {"ok": True, "name": doc.name, "is_active": doc.is_active}


@frappe.whitelist()
def initiate_call(
	to_number: str,
	from_number: str | None = None,
	reference_doctype: str | None = None,
	reference_docname: str | None = None,
):
	"""Initiate an outbound JustCall call and create a CRM Call Log."""
	_require_crm_user()
	to_number = (to_number or "").strip()
	if not to_number:
		frappe.throw(_("Destination phone number is required."), frappe.ValidationError)

	settings = frappe.get_single("CRM JustCall Settings")
	if not settings.enabled:
		return {
			"ok": False,
			"error_code": "INTEGRATION_DISABLED",
			"message": _("JustCall is currently disabled. Select another provider or enable JustCall."),
		}

	chosen_from = (from_number or "").strip()
	if not chosen_from:
		chosen_from = (
			frappe.db.get_value("CRM Telephony Agent", frappe.session.user, "justcall_number")
			or settings.default_outbound_number
			or frappe.db.get_value(
				"CRM JustCall Number",
				{"is_active": 1, "supports_outgoing": 1},
				"phone_number",
			)
			or ""
		)

	if not chosen_from:
		return {
			"ok": False,
			"error_code": "MISSING_CALLER_ID",
			"message": _("No active JustCall business phone number is configured."),
		}

	# Validate destination phone number and build official JustCall Slim Dialer URL
	normalized_to = normalize_e164_phone(to_number)
	try:
		dialer_url = build_dialer_url(to_number)
	except JustCallAPIError as exc:
		return {
			"ok": False,
			"error_code": exc.code,
			"message": str(exc),
		}

	# Verify chosen number is active if synced in CRM JustCall Number
	if frappe.db.exists("CRM JustCall Number", {"phone_number": chosen_from}):
		num_row = frappe.db.get_value(
			"CRM JustCall Number",
			{"phone_number": chosen_from},
			["is_active", "supports_outgoing"],
			as_dict=True,
		)
		if num_row and not num_row.is_active:
			return {
				"ok": False,
				"error_code": "NUMBER_DISABLED",
				"message": _("Selected JustCall number {0} is currently disabled.").format(chosen_from),
			}
		if num_row and not num_row.supports_outgoing:
			frappe.logger("justcall").warning(
				"Blocked outbound call using JustCall number %s (is_active=%s, supports_outgoing=%s)",
				mask_phone_number(chosen_from),
				num_row.is_active,
				num_row.supports_outgoing,
			)
			return {
				"ok": False,
				"error_code": "OUTGOING_NOT_SUPPORTED",
				"message": _(
					"Selected JustCall number {0} does not support outgoing calls. "
					"Re-sync JustCall numbers in JustCall Settings if outbound calling is enabled on your account."
				).format(chosen_from),
			}

	external_id = f"jc_{frappe.generate_hash(length=12)}"

	call_log = frappe.new_doc("CRM Call Log")
	call_log.id = external_id
	call_log.telephony_medium = "JustCall"
	call_log.medium = "JustCall"
	call_log.type = "Outgoing"
	call_log.status = "Initiated"
	setattr(call_log, "from", chosen_from)
	call_log.to = normalized_to
	call_log.business_number = chosen_from
	call_log.caller = frappe.session.user
	call_log.start_time = now_datetime()

	if reference_doctype and reference_docname:
		call_log.reference_doctype = reference_doctype
		call_log.reference_docname = reference_docname
		call_log.link_with_reference_doc(reference_doctype, reference_docname)
	else:
		ref_doctype, ref_name, _matched = _resolve_matched_reference(normalized_to)
		if ref_doctype and ref_name:
			call_log.reference_doctype = ref_doctype
			call_log.reference_docname = ref_name
			call_log.link_with_reference_doc(ref_doctype, ref_name)

	call_log.insert(ignore_permissions=True)

	frappe.publish_realtime(
		"justcall_call_status",
		{
			"call_id": call_log.name,
			"status": call_log.status,
			"mode": "dialer_url",
			"from": chosen_from,
			"to": normalized_to,
		},
		user=frappe.session.user,
	)

	return {
		"ok": True,
		"mode": "dialer_url",
		"dialer_url": dialer_url,
		"call_id": call_log.name,
		"external_id": external_id,
		"status": call_log.status,
		"from": chosen_from,
		"to": normalized_to,
		"provider": "JustCall",
		"reference_doctype": call_log.reference_doctype,
		"reference_docname": call_log.reference_docname,
		"message": _("JustCall dialer opened. Sign in to JustCall if prompted to place the call."),
	}


@frappe.whitelist()
def get_call_status(call_id: str):
	"""Return current CRM Call Log status for polling alongside realtime updates."""
	_require_crm_user()
	if not frappe.db.exists("CRM Call Log", call_id):
		frappe.throw(_("Call log not found."), frappe.DoesNotExistError)
	doc = frappe.get_doc("CRM Call Log", call_id)
	if not frappe.has_permission("CRM Call Log", "read", doc):
		frappe.throw(_("Not permitted."), frappe.PermissionError)
	return {
		"call_id": doc.name,
		"status": doc.status,
		"duration": doc.duration or 0,
		"call_outcome": doc.call_outcome or "",
		"recording_url": doc.recording_url or "",
	}


def _normalize_webhook_status(event_type: str, data: dict) -> str:
	call_info = data.get("call_info") if isinstance(data.get("call_info"), dict) else {}
	raw = (data.get("status") or call_info.get("disposition") or call_info.get("type") or "").strip().lower()
	if raw in STATUS_MAP:
		return STATUS_MAP[raw]
	return EVENT_STATUS_MAP.get(event_type, "In Progress")


@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep: guest-whitelisted-method
def webhook(**kwargs):
	"""
	Official JustCall webhook receiver with HMAC-SHA256 verification,
	idempotency, and out-of-order event protection.
	"""
	settings = frappe.get_single("CRM JustCall Settings")
	api_secret = settings.get_password("api_secret", raise_exception=False)
	if not api_secret:
		frappe.local.response.http_status_code = 401
		return {"status": "error", "message": _("JustCall API secret is not configured.")}

	body = {}
	if getattr(frappe, "request", None) and getattr(frappe.request, "is_json", False):
		try:
			body = frappe.request.get_json() or {}
		except Exception:
			body = {}
	if not body and hasattr(frappe.local, "form_dict"):
		body = dict(frappe.local.form_dict)
	body.update(kwargs)

	headers = getattr(getattr(frappe, "request", None), "headers", None) or {}
	signature = headers.get("x-justcall-signature") or headers.get("X-JustCall-Signature") or ""
	timestamp = (
		headers.get("x-justcall-request-timestamp") or headers.get("X-JustCall-Request-Timestamp") or ""
	)
	event_type = str(body.get("type") or "").strip()
	webhook_url = str(
		body.get("webhook_url")
		or settings.webhook_url
		or frappe.utils.get_url("/api/method/crm.integrations.justcall.api.webhook")
	).strip()

	if not verify_webhook_signature(api_secret, webhook_url, event_type, timestamp, signature):
		frappe.local.response.http_status_code = 401
		return {"status": "error", "message": _("Invalid JustCall webhook signature.")}

	request_id = str(body.get("request_id") or "").strip()
	cache = frappe.cache()
	if request_id:
		dedup_key = f"justcall_webhook_{request_id}"
		if cache.get_value(dedup_key):
			return {"status": "duplicate_ignored", "request_id": request_id}
		cache.set_value(dedup_key, 1, expires_in_sec=3600)

	data = body.get("data") if isinstance(body.get("data"), dict) else {}
	external_id = str(data.get("call_sid") or data.get("id") or "").strip()
	if not external_id:
		return {"status": "ignored", "reason": "missing_call_id"}

	call_info = data.get("call_info") if isinstance(data.get("call_info"), dict) else {}
	raw_dir = str(data.get("direction") or call_info.get("direction") or "Outgoing").strip().lower()
	direction = "Incoming" if raw_dir in ("incoming", "inbound") else "Outgoing"

	contact_number = str(data.get("contact_number") or "").strip()
	justcall_number = str(data.get("justcall_number") or "").strip()
	from_num = contact_number if direction == "Incoming" else (justcall_number or contact_number)
	to_num = justcall_number if direction == "Incoming" else (contact_number or justcall_number)

	new_status = _normalize_webhook_status(event_type, data)
	duration = int(data.get("duration") or call_info.get("duration") or 0)
	recording_url = str(data.get("recording") or data.get("recording_url") or "").strip()
	outcome = str(
		data.get("disposition") or call_info.get("disposition") or call_info.get("type") or ""
	).strip()

	existing_name = frappe.db.get_value("CRM Call Log", {"id": external_id}, "name")
	if existing_name:
		doc = frappe.get_doc("CRM Call Log", existing_name)
		current_rank = STATUS_RANK.get(doc.status, 0)
		incoming_rank = STATUS_RANK.get(new_status, 0)
		# Guard against out-of-order delivery downgrading a later or terminal state
		if incoming_rank >= current_rank:
			doc.status = new_status
	else:
		doc = frappe.new_doc("CRM Call Log")
		doc.id = external_id
		doc.telephony_medium = "JustCall"
		doc.medium = "JustCall"
		doc.type = direction
		doc.status = new_status
		setattr(doc, "from", from_num or "Unknown")
		doc.to = to_num or "Unknown"
		doc.business_number = justcall_number
		doc.start_time = get_datetime(data.get("call_date")) if data.get("call_date") else now_datetime()

	if duration and (not doc.duration or duration > int(doc.duration or 0)):
		doc.duration = duration
	if recording_url:
		doc.recording_url = recording_url
	if outcome:
		doc.call_outcome = outcome
	if new_status in ("Completed", "Failed", "Busy", "No Answer", "Canceled") and not doc.end_time:
		doc.end_time = now_datetime()

	# Track processed request_ids in metadata for durable idempotency
	meta = {}
	if doc.external_metadata:
		try:
			meta = json.loads(doc.external_metadata) or {}
		except Exception:
			meta = {}
	processed_ids = set(meta.get("processed_request_ids") or [])
	if request_id and request_id in processed_ids:
		return {"status": "duplicate_ignored", "call_id": doc.name}
	if request_id:
		processed_ids.add(request_id)
		meta["processed_request_ids"] = list(processed_ids)[-25:]
		doc.external_metadata = json.dumps(meta)

	# Link CRM Lead / Contact if not yet linked
	matched = None
	if contact_number and not doc.reference_docname:
		ref_doctype, ref_name, matched = _resolve_matched_reference(contact_number)
		if ref_doctype and ref_name:
			doc.reference_doctype = ref_doctype
			doc.reference_docname = ref_name
			doc.link_with_reference_doc(ref_doctype, ref_name)

	doc.save(ignore_permissions=True)

	# Mark webhook active on first verified delivery
	if settings.webhook_status != "Active":
		frappe.db.set_single_value("CRM JustCall Settings", "webhook_status", "Active")

	# Broadcast live status / incoming call notifications to logged-in CRM users
	event_payload = {
		"call_id": doc.name,
		"external_id": external_id,
		"status": doc.status,
		"direction": direction,
		"from": getattr(doc, "from", from_num),
		"to": doc.to,
		"business_number": justcall_number,
		"contact_number": contact_number,
		"matched_record": matched,
		"duration": doc.duration or 0,
	}
	if event_type == "call.incoming":
		frappe.publish_realtime("justcall_incoming_call", event_payload)
	else:
		frappe.publish_realtime("justcall_call_status", event_payload)

	return {"status": "ok", "call_id": doc.name, "call_status": doc.status}
