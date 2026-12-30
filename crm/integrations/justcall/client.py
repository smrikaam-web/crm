# Copyright (c) 2026, Smrikaam and contributors
# For license information, please see license.txt

import hashlib
import hmac
import re
from urllib.parse import quote

import requests

import frappe
from frappe import _

JUSTCALL_API_BASE_URL = "https://api.justcall.io/v2.1"
JUSTCALL_DIALER_URL = "https://app.justcall.io/dialer"
DEFAULT_TIMEOUT_SECONDS = 15


def mask_phone_number(phone: str | None) -> str:
	"""Redact phone numbers for safe logging, keeping only the last 4 digits."""
	digits = re.sub(r"\D", "", str(phone or ""))
	if not digits:
		return "***"
	if len(digits) <= 4:
		return "****"
	return f"****{digits[-4:]}"


def normalize_e164_phone(phone: str | None) -> str:
	"""Normalize a phone string into E.164 format (+<digits>) or return empty string if invalid."""
	raw = str(phone or "").strip()
	if not raw:
		return ""
	# Strip common formatting characters
	cleaned = re.sub(r"[\s().-]", "", raw)
	if cleaned.startswith("00") and len(cleaned) > 2:
		cleaned = "+" + cleaned[2:]
	if not re.fullmatch(r"\+?\d{7,15}", cleaned):
		return ""
	return cleaned if cleaned.startswith("+") else f"+{cleaned}"


def build_dialer_url(to_number: str) -> str:
	"""Build the official JustCall Slim Dialer URL for an E.164 destination number."""
	normalized = normalize_e164_phone(to_number)
	if not normalized:
		raise JustCallAPIError(
			_("Please provide a valid phone number (7 to 15 digits) in E.164 format."),
			status_code=400,
			code="INVALID_PHONE_NUMBER",
		)
	encoded = quote(normalized, safe="")
	return f"{JUSTCALL_DIALER_URL}?numbers={encoded}"


class JustCallAPIError(Exception):
	"""Raised when JustCall API returns an error or cannot be reached."""

	def __init__(self, message: str, status_code: int | None = None, code: str | None = None):
		super().__init__(message)
		self.status_code = status_code
		self.code = code or "JUSTCALL_API_ERROR"


class JustCallClient:
	"""Provider adapter for JustCall v2.1 REST API."""

	def __init__(self, api_key: str, api_secret: str, account_identifier: str | None = None):
		if not api_key or not api_secret:
			raise JustCallAPIError(
				_("JustCall API Key and API Secret are required."),
				status_code=400,
				code="MISSING_CREDENTIALS",
			)
		self.api_key = api_key.strip()
		self.api_secret = api_secret.strip()
		self.account_identifier = (account_identifier or "").strip()

	@classmethod
	def from_settings(cls, require_enabled: bool = True):
		settings = frappe.get_single("CRM JustCall Settings")
		if require_enabled and not settings.enabled:
			raise JustCallAPIError(
				_("JustCall integration is disabled."),
				status_code=400,
				code="INTEGRATION_DISABLED",
			)
		api_key = settings.api_key
		api_secret = settings.get_password("api_secret", raise_exception=False)
		return cls(
			api_key=api_key,
			api_secret=api_secret,
			account_identifier=getattr(settings, "account_identifier", None),
		)

	def _headers(self) -> dict[str, str]:
		return {
			"Authorization": f"{self.api_key}:{self.api_secret}",
			"Accept": "application/json",
			"Content-Type": "application/json",
		}

	def _request(self, method: str, path_or_url: str, params=None, json_body=None) -> dict:
		url = (
			path_or_url
			if path_or_url.startswith("https://")
			else f"{JUSTCALL_API_BASE_URL}/{path_or_url.lstrip('/')}"
		)
		try:
			resp = requests.request(
				method=method.upper(),
				url=url,
				headers=self._headers(),
				params=params,
				json=json_body,
				timeout=DEFAULT_TIMEOUT_SECONDS,
			)
		except requests.Timeout as exc:
			raise JustCallAPIError(
				_("JustCall API request timed out. Please try again."),
				status_code=504,
				code="NETWORK_TIMEOUT",
			) from exc
		except requests.RequestException as exc:
			raise JustCallAPIError(
				_("Unable to reach JustCall API: {0}").format(str(exc)),
				status_code=502,
				code="NETWORK_ERROR",
			) from exc

		try:
			payload = resp.json()
		except Exception:
			payload = {"message": resp.text}

		if resp.status_code == 401:
			raise JustCallAPIError(
				_("Invalid JustCall API credentials."),
				status_code=401,
				code="INVALID_CREDENTIALS",
			)
		if resp.status_code == 403:
			msg = payload.get("message") or _("This JustCall feature is not available on your current plan.")
			raise JustCallAPIError(msg, status_code=403, code="PLAN_OR_PERMISSION_DENIED")
		if resp.status_code == 429:
			raise JustCallAPIError(
				_("JustCall API rate limit reached. Please wait a moment and retry."),
				status_code=429,
				code="RATE_LIMITED",
			)
		if resp.status_code >= 400:
			msg = payload.get("message") or payload.get("error") or f"HTTP {resp.status_code}"
			raise JustCallAPIError(
				_("JustCall API error: {0}").format(msg),
				status_code=resp.status_code,
				code="API_ERROR",
			)

		return payload if isinstance(payload, dict) else {"data": payload}

	@staticmethod
	def _extract_phone_numbers_batch(payload: dict) -> list[dict]:
		if not isinstance(payload, dict):
			return []
		data = payload.get("data")
		if isinstance(data, list):
			return data
		if isinstance(data, dict):
			for key in ("phone_numbers", "numbers", "items"):
				if isinstance(data.get(key), list):
					return data[key]
		for key in ("phone_numbers", "numbers"):
			if isinstance(payload.get(key), list):
				return payload[key]
		return []

	def list_phone_numbers(self, per_page: int = 50) -> list[dict]:
		"""Fetch all phone numbers from JustCall v2.1 /phone-numbers endpoint."""
		numbers: list[dict] = []
		next_url: str | None = "phone-numbers"
		# JustCall v2.1 pagination is 0-indexed (page=0 is the first page)
		params: dict | None = {"per_page": per_page, "page": 0}

		for _page_guard in range(20):
			if not next_url:
				break
			payload = self._request("GET", next_url, params=params)
			batch = self._extract_phone_numbers_batch(payload)
			numbers.extend(batch)
			pagination = payload.get("pagination") if isinstance(payload.get("pagination"), dict) else {}
			next_url = payload.get("next_page_link") or pagination.get("next_page_link") or None
			params = None  # next_page_link already includes query string

		return numbers

	def test_connection(self) -> list[dict]:
		"""Verify API credentials by fetching phone numbers from JustCall."""
		payload = self._request("GET", "phone-numbers", params={"per_page": 10, "page": 0})
		return self._extract_phone_numbers_batch(payload)

	def initiate_call(self, to_number: str, from_number: str | None = None) -> dict:
		"""Deprecated: JustCall v2.1 has no standard REST POST /v2.1/calls endpoint."""
		raise JustCallAPIError(
			_(
				"JustCall API v2.1 does not support initiating standard outbound calls via POST /v2.1/calls. "
				"Use the official JustCall Slim Dialer URL scheme instead."
			),
			status_code=405,
			code="UNSUPPORTED_ENDPOINT",
		)

	def get_call(self, call_id: str) -> dict:
		"""Fetch call details by external JustCall call ID."""
		return self._request("GET", f"calls/{call_id}")


def verify_webhook_signature(
	api_secret: str,
	webhook_url: str,
	event_type: str,
	timestamp: str,
	signature: str,
) -> bool:
	"""Verify JustCall HMAC-SHA256 webhook signature."""
	if not (api_secret and webhook_url and event_type and timestamp and signature):
		return False

	encoded_url = quote(webhook_url, safe="-_.!~*'()")
	payload_string = f"{api_secret}|{encoded_url}|{event_type}|{timestamp}"
	expected = hmac.new(
		api_secret.encode("utf-8"),
		payload_string.encode("utf-8"),
		hashlib.sha256,
	).hexdigest()
	return hmac.compare_digest(expected, str(signature).strip())
