from __future__ import annotations

import json
import re
from typing import Any

import frappe
from frappe import _

from crm.utils import sales_user_only

CRM_ADMIN_ROLES = {"System Manager", "Sales Manager", "Sales Master Manager"}

VALID_STATUSES = ["To Do", "In Progress", "Pending", "Callback", "Follow up", "Not Interested"]
LEGACY_STATUSES = ["Completed", "Follow-up Required"]

COUNTRY_TIMEZONE_MAP = {
	"india": "Asia/Kolkata",
	"singapore": "Asia/Singapore",
	"malaysia": "Asia/Kuala_Lumpur",
	"australia": "Australia/Sydney",
	"united kingdom": "Europe/London",
	"uk": "Europe/London",
	"great britain": "Europe/London",
	"united states": "America/New_York",
	"united states of america": "America/New_York",
	"usa": "America/New_York",
	"us": "America/New_York",
	"canada": "America/Toronto",
	"germany": "Europe/Berlin",
	"france": "Europe/Paris",
	"italy": "Europe/Rome",
	"spain": "Europe/Madrid",
	"netherlands": "Europe/Amsterdam",
	"belgium": "Europe/Brussels",
	"switzerland": "Europe/Zurich",
	"sweden": "Europe/Stockholm",
	"norway": "Europe/Oslo",
	"denmark": "Europe/Copenhagen",
	"finland": "Europe/Helsinki",
	"ireland": "Europe/Dublin",
	"poland": "Europe/Warsaw",
	"austria": "Europe/Vienna",
	"portugal": "Europe/Lisbon",
	"greece": "Europe/Athens",
	"turkey": "Europe/Istanbul",
	"russia": "Europe/Moscow",
	"united arab emirates": "Asia/Dubai",
	"uae": "Asia/Dubai",
	"saudi arabia": "Asia/Riyadh",
	"qatar": "Asia/Qatar",
	"kuwait": "Asia/Kuwait",
	"bahrain": "Asia/Bahrain",
	"oman": "Asia/Muscat",
	"japan": "Asia/Tokyo",
	"china": "Asia/Shanghai",
	"hong kong": "Asia/Hong_Kong",
	"taiwan": "Asia/Taipei",
	"south korea": "Asia/Seoul",
	"indonesia": "Asia/Jakarta",
	"philippines": "Asia/Manila",
	"thailand": "Asia/Bangkok",
	"vietnam": "Asia/Ho_Chi_Minh",
	"new zealand": "Pacific/Auckland",
	"south africa": "Africa/Johannesburg",
	"egypt": "Africa/Cairo",
	"nigeria": "Africa/Lagos",
	"kenya": "Africa/Nairobi",
	"brazil": "America/Sao_Paulo",
	"mexico": "America/Mexico_City",
	"argentina": "America/Argentina/Buenos_Aires",
	"chile": "America/Santiago",
	"colombia": "America/Bogota",
	"peru": "America/Lima",
	"bangladesh": "Asia/Dhaka",
	"pakistan": "Asia/Karachi",
	"sri lanka": "Asia/Colombo",
	"nepal": "Asia/Kathmandu",
	"israel": "Asia/Jerusalem",
	"ph": "Asia/Manila",
	"qa": "Asia/Qatar",
	"om": "Asia/Muscat",
	"be": "Europe/Brussels",
	"nl": "Europe/Amsterdam",
	"in": "Asia/Kolkata",
	"sg": "Asia/Singapore",
	"my": "Asia/Kuala_Lumpur",
	"au": "Australia/Sydney",
	"ca": "America/Toronto",
	"de": "Europe/Berlin",
	"fr": "Europe/Paris",
	"it": "Europe/Rome",
	"es": "Europe/Madrid",
	"ch": "Europe/Zurich",
	"at": "Europe/Vienna",
	"ie": "Europe/Dublin",
	"se": "Europe/Stockholm",
	"no": "Europe/Oslo",
	"dk": "Europe/Copenhagen",
	"fi": "Europe/Helsinki",
	"pl": "Europe/Warsaw",
	"pt": "Europe/Lisbon",
	"gr": "Europe/Athens",
	"tr": "Europe/Istanbul",
	"ru": "Europe/Moscow",
	"sa": "Asia/Riyadh",
	"kw": "Asia/Kuwait",
	"bh": "Asia/Bahrain",
	"ae": "Asia/Dubai",
	"jp": "Asia/Tokyo",
	"cn": "Asia/Shanghai",
	"kr": "Asia/Seoul",
	"id": "Asia/Jakarta",
	"th": "Asia/Bangkok",
	"vn": "Asia/Ho_Chi_Minh",
	"nz": "Pacific/Auckland",
	"za": "Africa/Johannesburg",
	"eg": "Africa/Cairo",
	"ng": "Africa/Lagos",
	"ke": "Africa/Nairobi",
	"br": "America/Sao_Paulo",
	"mx": "America/Mexico_City",
	"ar": "America/Argentina/Buenos_Aires",
	"cl": "America/Santiago",
	"co": "America/Bogota",
	"pe": "America/Lima",
	"bd": "Asia/Dhaka",
	"pk": "Asia/Karachi",
	"lk": "Asia/Colombo",
	"np": "Asia/Kathmandu",
	"il": "Asia/Jerusalem",
}

TZ_ABBR_OVERRIDES = {
	"Asia/Singapore": "SGT",
	"Asia/Kuala_Lumpur": "MYT",
	"Asia/Dubai": "GST",
	"Asia/Hong_Kong": "HKT",
	"Asia/Bangkok": "ICT",
	"Asia/Jakarta": "WIB",
	"Asia/Manila": "PHT",
	"Asia/Riyadh": "AST",
	"Africa/Johannesburg": "SAST",
	"Asia/Shanghai": "CST",
	"Asia/Tokyo": "JST",
	"Asia/Seoul": "KST",
}


def format_timezone_label(tz_str: str | None, country: str | None = None) -> str:
	"""Convert IANA or raw timezone to user-friendly DST-aware string e.g. 'GMT+5:30 (IST)'."""
	if not tz_str or tz_str == "Not Available":
		if country:
			tz_str = get_timezone_for_country(country)
	if not tz_str or tz_str == "Not Available":
		return "Not Available"

	if str(tz_str).startswith("GMT"):
		return str(tz_str)

	try:
		from datetime import datetime
		from zoneinfo import ZoneInfo

		now_dt = datetime.now(ZoneInfo(tz_str))
		offset = now_dt.utcoffset()
		if offset is None:
			return tz_str

		total_seconds = int(offset.total_seconds())
		sign = "+" if total_seconds >= 0 else "-"
		abs_seconds = abs(total_seconds)
		hours = abs_seconds // 3600
		minutes = (abs_seconds % 3600) // 60
		gmt_str = f"GMT{sign}{hours}:{minutes:02d}" if minutes > 0 else f"GMT{sign}{hours}"

		abbr = TZ_ABBR_OVERRIDES.get(tz_str)
		if not abbr:
			tzname = now_dt.tzname()
			if tzname and not (tzname.startswith(("+", "-")) or tzname.isdigit()):
				abbr = tzname

		return f"{gmt_str} ({abbr})" if abbr else gmt_str
	except Exception:
		return str(tz_str)


def get_timezone_for_country(country: str | None) -> str:
	"""Derive primary IANA timezone from country identifier."""
	if not country:
		return "Not Available"
	cleaned = country.strip().lower()
	if cleaned in COUNTRY_TIMEZONE_MAP:
		return COUNTRY_TIMEZONE_MAP[cleaned]
	for c_key, c_tz in COUNTRY_TIMEZONE_MAP.items():
		if c_key in cleaned or cleaned in c_key:
			return c_tz
	return "Not Available"


def is_valid_iana(tz_str: str | None) -> bool:
	"""Check if the string is a valid IANA timezone identifier."""
	if not tz_str:
		return False
	tz_clean = str(tz_str).strip()
	if not tz_clean or tz_clean in ("Not Available", "—"):
		return False
	if tz_clean.startswith(("GMT", "UTC")):
		return False
	try:
		from zoneinfo import ZoneInfo

		ZoneInfo(tz_clean)
		return True
	except Exception:
		return False


def resolve_country_for_contact(contact_name: str, org_name: str | None = None) -> str | None:
	"""Retrieve country from Contact custom_country, or linked Address record via Contact or Organization."""
	if not contact_name:
		return None

	# 1. Direct custom_country on Contact
	try:
		c_val = frappe.db.get_value("Contact", contact_name, "custom_country")
		if c_val and str(c_val).strip() and str(c_val).strip() not in ("Not Available", "—"):
			return str(c_val).strip()
	except Exception:
		pass

	# 2. Address directly linked to Contact
	country_res = frappe.db.sql(
		"""
		SELECT a.country FROM `tabAddress` a
		JOIN `tabDynamic Link` dl ON dl.parent = a.name
		WHERE dl.link_doctype = 'Contact' AND dl.link_name = %s AND (a.country IS NOT NULL AND a.country != '')
		ORDER BY a.creation desc LIMIT 1
	""",
		contact_name,
	)
	if country_res and country_res[0][0]:
		return country_res[0][0]

	# 3. Address linked to Organization
	if org_name:
		country_res = frappe.db.sql(
			"""
			SELECT a.country FROM `tabAddress` a
			JOIN `tabDynamic Link` dl ON dl.parent = a.name
			WHERE dl.link_doctype = 'CRM Organization' AND dl.link_name = %s AND (a.country IS NOT NULL AND a.country != '')
			ORDER BY a.creation desc LIMIT 1
		""",
			org_name,
		)
		if country_res and country_res[0][0]:
			return country_res[0][0]

	# 4. CRM Daily Allocation linked to Contact
	alloc_country = frappe.db.get_value(
		"CRM Daily Allocation",
		{"contact": contact_name, "country": ["is", "set"]},
		"country",
	)
	if alloc_country and alloc_country not in ("Not Available", "—"):
		return alloc_country

	return None


def is_admin_user(user: str | None = None) -> bool:
	"""Check if the user is an Administrator or has Admin/Manager roles in CRM."""
	if not user:
		user = frappe.session.user
	if user == "Administrator":
		return True
	user_roles = set(frappe.get_roles(user))
	return bool(user_roles.intersection(CRM_ADMIN_ROLES))


@frappe.whitelist()
@sales_user_only
def get_daily_allocation_summary(date: str | None = None) -> dict[str, Any]:
	"""Return daily allocation summary counts for a given date.

	Admins receive aggregate numbers across all active users plus a per-user breakdown.
	Standard users receive ONLY their own counts for that date.
	"""
	allocation_date = date or frappe.utils.today()
	current_user = frappe.session.user
	is_admin = is_admin_user(current_user)

	if not is_admin:
		# Standard user: strictly return own metrics
		tasks = frappe.get_all(
			"CRM Daily Allocation",
			filters={"assigned_to": current_user, "allocation_date": allocation_date},
			fields=["status"],
		)
		total = len(tasks)
		to_do = sum(1 for t in tasks if t.status == "To Do")
		in_progress = sum(1 for t in tasks if t.status == "In Progress")
		pending = sum(1 for t in tasks if t.status == "Pending")
		callback = sum(1 for t in tasks if t.status == "Callback")
		follow_up = sum(1 for t in tasks if t.status in ("Follow up", "Follow-up Required"))
		not_interested = sum(1 for t in tasks if t.status == "Not Interested")
		completed = sum(1 for t in tasks if t.status == "Completed")

		return {
			"is_admin": False,
			"date": str(allocation_date),
			"user": current_user,
			"total_tasks": total,
			"to_do": to_do,
			"in_progress": in_progress,
			"pending": pending,
			"callback": callback,
			"follow_up": follow_up,
			"not_interested": not_interested,
			"completed": completed,
			"users": [],
		}

	# Admin path: retrieve all active assignable users and their allocations
	assignable_users = get_assignable_users()
	all_allocations = frappe.get_all(
		"CRM Daily Allocation",
		filters={"allocation_date": allocation_date},
		fields=["name", "assigned_to", "status"],
	)

	# Aggregate per user
	user_stats = {}
	for u in assignable_users:
		user_stats[u["name"]] = {
			"user": u["name"],
			"full_name": u["full_name"],
			"email": u["email"],
			"user_image": u.get("user_image"),
			"total": 0,
			"to_do": 0,
			"in_progress": 0,
			"pending": 0,
			"callback": 0,
			"follow_up": 0,
			"not_interested": 0,
			"completed": 0,
		}

	# Pre-fetch user full names for any unlisted assigned users
	missing_users = {
		a.assigned_to for a in all_allocations if a.assigned_to and a.assigned_to not in user_stats
	}
	extra_name_map = {}
	if missing_users:
		extra_users = frappe.get_all(
			"User", filters={"name": ["in", list(missing_users)]}, fields=["name", "full_name"]
		)
		extra_name_map = {u.name: u.full_name or u.name for u in extra_users}

	total_tasks = len(all_allocations)
	tot_to_do = 0
	tot_in_progress = 0
	tot_pending = 0
	tot_callback = 0
	tot_follow_up = 0
	tot_not_interested = 0
	tot_completed = 0

	for alloc in all_allocations:
		assigned_user = alloc.assigned_to
		st = alloc.status or "To Do"

		if st == "To Do":
			tot_to_do += 1
		elif st == "In Progress":
			tot_in_progress += 1
		elif st == "Callback":
			tot_callback += 1
		elif st in ("Follow up", "Follow-up Required"):
			tot_follow_up += 1
		elif st == "Not Interested":
			tot_not_interested += 1
		elif st == "Completed":
			tot_completed += 1
		else:
			tot_pending += 1

		if assigned_user in user_stats:
			user_stats[assigned_user]["total"] += 1
			if st == "To Do":
				user_stats[assigned_user]["to_do"] += 1
			elif st == "In Progress":
				user_stats[assigned_user]["in_progress"] += 1
			elif st == "Callback":
				user_stats[assigned_user]["callback"] += 1
			elif st in ("Follow up", "Follow-up Required"):
				user_stats[assigned_user]["follow_up"] += 1
			elif st == "Not Interested":
				user_stats[assigned_user]["not_interested"] += 1
			elif st == "Completed":
				user_stats[assigned_user]["completed"] += 1
			else:
				user_stats[assigned_user]["pending"] += 1
		else:
			# If user was assigned in DB but not in current active user list
			user_full_name = extra_name_map.get(assigned_user) or assigned_user
			user_stats[assigned_user] = {
				"user": assigned_user,
				"full_name": user_full_name,
				"email": assigned_user,
				"user_image": None,
				"total": 1,
				"to_do": 1 if st == "To Do" else 0,
				"in_progress": 1 if st == "In Progress" else 0,
				"pending": 1 if st == "Pending" else 0,
				"callback": 1 if st == "Callback" else 0,
				"follow_up": 1 if st in ("Follow up", "Follow-up Required") else 0,
				"not_interested": 1 if st == "Not Interested" else 0,
				"completed": 1 if st == "Completed" else 0,
			}

	return {
		"is_admin": True,
		"date": str(allocation_date),
		"total_users": len(assignable_users),
		"total_tasks": total_tasks,
		"to_do": tot_to_do,
		"in_progress": tot_in_progress,
		"pending": tot_pending,
		"callback": tot_callback,
		"follow_up": tot_follow_up,
		"not_interested": tot_not_interested,
		"completed": tot_completed,
		"users": list(user_stats.values()),
	}


@frappe.whitelist()
@sales_user_only
def get_allocated_tasks(
	date: str | None = None,
	user: str | None = None,
	status: str | None = None,
	search: str | None = None,
	limit: int | None = None,
	offset: int | None = None,
	page_length: int | None = None,
	start: int | None = None,
	as_dict: bool | int | None = None,
	with_counts: bool | int | None = None,
) -> list[dict[str, Any]] | dict[str, Any]:
	"""Return task details with server-side pagination and status count aggregation.

	Standard users are strictly restricted to their own tasks.
	Admin users can inspect any user's tasks or all tasks for the given date.
	"""
	eff_limit = limit if limit is not None else page_length
	eff_offset = offset if offset is not None else (start or 0)
	return_dict = bool(as_dict or with_counts)

	current_user = frappe.session.user
	is_admin = is_admin_user(current_user)

	where_clauses = ["1=1"]
	params = {}

	# Date filter: default to date provided (if provided)
	if date and date not in ("all", "*"):
		where_clauses.append("da.allocation_date = %(allocation_date)s")
		params["allocation_date"] = date

	# User permission check & filtering
	if not is_admin:
		if user and user != current_user:
			frappe.throw(_("Permission denied. You can only view your own tasks."), frappe.PermissionError)
		where_clauses.append("da.assigned_to = %(assigned_to)s")
		params["assigned_to"] = current_user
	else:
		if user and user not in ("all", "*"):
			where_clauses.append("da.assigned_to = %(assigned_to)s")
			params["assigned_to"] = user

	# Base where clause before status and search (for tab status counts)
	base_where_sql = " AND ".join(where_clauses)

	# Aggregate counts for all tabs for this user/date
	status_counts = {
		"To Do": 0,
		"In Progress": 0,
		"Pending": 0,
		"Callback": 0,
		"Follow up": 0,
		"Not Interested": 0,
	}

	st_rows = frappe.db.sql(
		f"""
		SELECT da.status, COUNT(*) as cnt
		FROM `tabCRM Daily Allocation` da
		WHERE {base_where_sql}
		GROUP BY da.status
	""",
		params,
		as_dict=True,
	)

	for sr in st_rows:
		raw_st = sr.status or "To Do"
		if raw_st == "Follow-up Required":
			mapped_st = "Follow up"
		elif raw_st == "Completed" or raw_st not in VALID_STATUSES:
			mapped_st = "To Do"
		else:
			mapped_st = raw_st
		if mapped_st in status_counts:
			status_counts[mapped_st] += sr.cnt or 0
		else:
			status_counts["To Do"] += sr.cnt or 0

	# Status filter
	if status and status not in ("all", "*"):
		if status == "To Do":
			where_clauses.append(
				"(da.status IN ('To Do', 'Completed') OR da.status IS NULL OR da.status = '' "
				"OR da.status NOT IN ('In Progress', 'Pending', 'Callback', 'Follow up', 'Follow-up Required', 'Not Interested'))"
			)
		elif status == "Follow up":
			where_clauses.append("da.status IN ('Follow up', 'Follow-up Required')")
		elif status in VALID_STATUSES:
			where_clauses.append("da.status = %(status_filter)s")
			params["status_filter"] = status

	# Search filter
	search_clean = (search or "").strip()
	if search_clean:
		params["search_like"] = f"%{search_clean}%"
		where_clauses.append("""(
			da.contact_name LIKE %(search_like)s
			OR da.organization LIKE %(search_like)s
			OR da.email LIKE %(search_like)s
			OR da.mobile_no LIKE %(search_like)s
			OR da.country LIKE %(search_like)s
			OR da.timezone LIKE %(search_like)s
			OR da.notes LIKE %(search_like)s
			OR c.designation LIKE %(search_like)s
		)""")

	full_where_sql = " AND ".join(where_clauses)

	# Total count query for current filters
	count_res = frappe.db.sql(
		f"""
		SELECT COUNT(*) as total
		FROM `tabCRM Daily Allocation` da
		LEFT JOIN `tabContact` c ON c.name = da.contact
		WHERE {full_where_sql}
	""",
		params,
		as_dict=True,
	)
	total_count = count_res[0].total if count_res else 0

	# Limit / Offset clause
	limit_clause = ""
	if eff_limit is not None and int(eff_limit) > 0:
		limit_val = int(eff_limit)
		offset_val = int(eff_offset or 0)
		limit_clause = f"LIMIT {limit_val} OFFSET {offset_val}"

	query = frappe.db.sql(
		f"""
		SELECT
			da.name,
			da.assigned_to,
			da.allocated_by,
			da.allocation_date,
			da.status,
			da.contact,
			da.contact_name,
			da.organization,
			da.email,
			da.mobile_no,
			da.country,
			da.timezone,
			da.notes,
			da.follow_up_date,
			da.creation,
			da.modified,
			c.designation,
			c.custom_country,
			c.custom_timezone,
			c.company_name AS contact_company,
			c.creation AS contact_creation,
			c.modified AS contact_modified
		FROM `tabCRM Daily Allocation` da
		LEFT JOIN `tabContact` c ON c.name = da.contact
		WHERE {full_where_sql}
		ORDER BY da.modified DESC, da.creation DESC
		{limit_clause}
	""",
		params,
		as_dict=True,
	)

	# Batch cache user names
	all_user_ids = {row.assigned_to for row in query if row.assigned_to} | {
		row.allocated_by for row in query if row.allocated_by
	}
	user_names = {}
	if all_user_ids:
		u_records = frappe.get_all(
			"User", filters={"name": ["in", list(all_user_ids)]}, fields=["name", "full_name"]
		)
		for u in u_records:
			user_names[u.name] = u.full_name or u.name

	# Batch resolve countries for contacts/orgs lacking country
	contacts_needing_country = {row.contact for row in query if not row.country and row.contact}
	orgs_needing_country = {row.organization for row in query if not row.country and row.organization}
	batched_countries = {}
	if contacts_needing_country or orgs_needing_country:
		conditions = []
		addr_params = {}
		if contacts_needing_country:
			conditions.append("(dl.link_doctype = 'Contact' AND dl.link_name IN %(contacts)s)")
			addr_params["contacts"] = tuple(contacts_needing_country)
		if orgs_needing_country:
			conditions.append("(dl.link_doctype = 'CRM Organization' AND dl.link_name IN %(orgs)s)")
			addr_params["orgs"] = tuple(orgs_needing_country)
		if conditions:
			where_addr_sql = " OR ".join(conditions)
			addr_rows = frappe.db.sql(
				f"""
				SELECT dl.link_doctype, dl.link_name, a.country
				FROM `tabAddress` a
				JOIN `tabDynamic Link` dl ON dl.parent = a.name
				WHERE ({where_addr_sql}) AND (a.country IS NOT NULL AND a.country != '')
				ORDER BY a.creation DESC
			""",
				addr_params,
				as_dict=True,
			)
			for ar in addr_rows:
				k = (ar.link_doctype, ar.link_name)
				if k not in batched_countries:
					batched_countries[k] = ar.country

	results = []
	for row in query:
		designation = row.designation or ""
		assigned_id = row.assigned_to
		alloc_by_id = row.allocated_by

		# Country and Timezone resolution
		c_val = row.get("country") or row.get("custom_country")
		if not c_val:
			c_val = batched_countries.get(("Contact", row.contact)) or batched_countries.get(
				("CRM Organization", row.organization)
			)
		display_country = c_val or "Not Available"

		tz_val = row.get("timezone") or row.get("custom_timezone")
		if not tz_val or tz_val == "Not Available":
			tz_val = get_timezone_for_country(c_val) if c_val else "Not Available"
		display_timezone = format_timezone_label(tz_val, c_val)

		iana_tz = tz_val if is_valid_iana(tz_val) else ""
		if not iana_tz and display_country and display_country != "Not Available":
			country_tz = get_timezone_for_country(display_country)
			if is_valid_iana(country_tz):
				iana_tz = country_tz

		# Clean status mapping
		st_val = row.status or "To Do"
		if st_val == "Follow-up Required":
			st_val = "Follow up"
		elif st_val == "Completed" or st_val not in VALID_STATUSES:
			st_val = "To Do"

		results.append(
			{
				"name": str(row.name),
				"contact": row.contact,
				"contact_name": row.contact_name or row.contact,
				"prospect_name": row.contact_name or row.contact,
				"organization": row.organization or row.contact_company or "",
				"designation": designation,
				"email": row.email or "",
				"mobile_no": row.mobile_no or "",
				"country": display_country,
				"timezone": display_timezone,
				"raw_timezone": iana_tz or tz_val or "",
				"iana_timezone": iana_tz or "",
				"allocation_date": str(row.allocation_date),
				"assigned_to": row.assigned_to,
				"assigned_to_name": user_names.get(assigned_id, assigned_id or ""),
				"allocated_by": row.allocated_by,
				"allocated_by_name": user_names.get(alloc_by_id, alloc_by_id or ""),
				"status": st_val,
				"notes": row.notes or "",
				"follow_up_date": str(row.follow_up_date) if row.follow_up_date else "",
				"creation": str(row.contact_creation or row.creation),
				"task_creation": str(row.creation),
				"modified": str(row.modified),
				"contact_modified": str(row.contact_modified or row.modified),
			}
		)

	if return_dict:
		return {
			"tasks": results,
			"total_count": total_count,
			"status_counts": status_counts,
			"limit": eff_limit,
			"offset": eff_offset,
		}

	return results


def sync_contact_daily_allocation(
	contact_name: str,
	assigned_to: str,
	allocated_by: str | None = None,
	allocation_date: str | None = None,
	status: str = "To Do",
) -> Any:
	"""Automatically create or update the CRM Daily Allocation task when a Contact is assigned.

	Ensures:
	- No duplicate tasks: if an allocation already exists for this contact, update it.
	- Reassigning updates the existing task record, sets assigned_to to the new user, and status to 'To Do'.
	- Resolves organization, email, mobile_no, country, and timezone from the contact.
	- Sets allocation_date (defaults to today).
	- Emits realtime socket event so My Tasks and Contacts lists refresh automatically without browser reload.
	"""
	if not contact_name or not frappe.db.exists("Contact", contact_name):
		return None

	contact_doc = frappe.get_doc("Contact", contact_name)

	# 1. Resolve contact details
	full_name = (
		contact_doc.full_name
		or f"{contact_doc.first_name or ''} {contact_doc.last_name or ''}".strip()
		or contact_name
	)
	c_email = (
		contact_doc.email_id or (contact_doc.email_ids[0].email_id if contact_doc.email_ids else "") or ""
	)
	c_phone = contact_doc.mobile_no or (contact_doc.phone_nos[0].phone if contact_doc.phone_nos else "") or ""

	# Organization resolution
	org_name = contact_doc.company_name or ""
	if not org_name and contact_doc.links:
		for l in contact_doc.links:
			if l.link_doctype == "CRM Organization":
				org_name = l.link_name
				break

	# Country and Timezone resolution
	cntry = resolve_country_for_contact(contact_name, org_name)
	tz = get_timezone_for_country(cntry) if cntry else "Not Available"

	alloc_date = allocation_date or frappe.utils.today()
	allocator = allocated_by or frappe.session.user or "Administrator"

	# 2. Check existing allocation records for this contact (prevent duplicates!)
	existing_tasks = frappe.get_all(
		"CRM Daily Allocation",
		filters={"contact": contact_name},
		fields=["name", "assigned_to", "status"],
		order_by="modified desc",
	)

	alloc_doc = None
	if existing_tasks:
		# Update the primary existing record
		primary_name = existing_tasks[0]["name"]
		alloc_doc = frappe.get_doc("CRM Daily Allocation", primary_name)
		alloc_doc.assigned_to = assigned_to
		alloc_doc.allocated_by = allocator
		alloc_doc.allocation_date = alloc_date
		alloc_doc.status = status or "To Do"
		alloc_doc.contact_name = full_name
		alloc_doc.organization = org_name
		alloc_doc.email = c_email
		alloc_doc.mobile_no = c_phone
		alloc_doc.country = cntry or ""
		alloc_doc.timezone = tz if tz != "Not Available" else ""
		alloc_doc.flags.ignore_permissions = True
		alloc_doc.save()

		# Delete any redundant duplicates if they exist in DB
		if len(existing_tasks) > 1:
			for redundant in existing_tasks[1:]:
				frappe.delete_doc(
					"CRM Daily Allocation", redundant["name"], force=True, ignore_permissions=True
				)
	else:
		# Create new task
		alloc_doc = frappe.new_doc("CRM Daily Allocation")
		alloc_doc.assigned_to = assigned_to
		alloc_doc.allocated_by = allocator
		alloc_doc.allocation_date = alloc_date
		alloc_doc.status = status or "To Do"
		alloc_doc.contact = contact_name
		alloc_doc.contact_name = full_name
		alloc_doc.organization = org_name
		alloc_doc.email = c_email
		alloc_doc.mobile_no = c_phone
		alloc_doc.country = cntry or ""
		alloc_doc.timezone = tz if tz != "Not Available" else ""
		alloc_doc.flags.ignore_permissions = True
		alloc_doc.insert()

	# 3. Synchronize Contact._assign so it reflects only this assignee
	try:
		frappe.db.set_value(
			"Contact",
			contact_name,
			{
				"_assign": json.dumps([assigned_to]),
				"custom_is_dropped": 0,
			},
			update_modified=False,
		)
	except Exception:
		pass

	# 4. Publish realtime event for automatic UI update without browser refresh
	if not getattr(frappe.flags, "in_bulk_assign", False):
		try:
			payload = {
				"user": assigned_to,
				"contact": contact_name,
				"allocation_date": str(alloc_date),
				"task_id": alloc_doc.name,
			}
			frappe.publish_realtime("crm_tasks_updated", payload, after_commit=True)
		except Exception:
			pass

	return alloc_doc


def clear_contact_daily_allocation(contact_name: str) -> None:
	"""Remove allocation tasks when a Contact is unassigned or marked dropped."""
	if not contact_name:
		return
	frappe.db.delete("CRM Daily Allocation", {"contact": contact_name})
	try:
		frappe.publish_realtime(
			"crm_tasks_updated",
			{"contact": contact_name, "cleared": True},
			after_commit=True,
		)
	except Exception:
		pass


def sync_contact_assignment_to_user(contact_name: str, new_user: str) -> None:
	"""Synchronize Contact _assign and ToDo records when reassigned."""
	if not contact_name or not frappe.db.exists("Contact", contact_name):
		return

	# 1. Update Contact._assign
	frappe.db.set_value(
		"Contact",
		contact_name,
		{
			"_assign": json.dumps([new_user]),
			"custom_is_dropped": 0,
		},
		update_modified=False,
	)

	# 2. Cancel old open ToDos for other users
	old_todos = frappe.get_all(
		"ToDo",
		filters={
			"reference_type": "Contact",
			"reference_name": contact_name,
			"status": "Open",
			"allocated_to": ["!=", new_user],
		},
		pluck="name",
	)
	for ot in old_todos:
		frappe.db.set_value("ToDo", ot, "status", "Cancelled")

	# 3. Ensure an open ToDo exists for new_user
	existing_todo = frappe.db.get_value(
		"ToDo",
		{
			"reference_type": "Contact",
			"reference_name": contact_name,
			"allocated_to": new_user,
			"status": "Open",
		},
		"name",
	)
	if not existing_todo:
		new_todo = frappe.new_doc("ToDo")
		new_todo.reference_type = "Contact"
		new_todo.reference_name = contact_name
		new_todo.allocated_to = new_user
		new_todo.assigned_by = frappe.session.user
		new_todo.status = "Open"
		new_todo.date = frappe.utils.today()
		new_todo.description = _("Assignment for Contact {0}").format(contact_name)
		new_todo.flags.ignore_permissions = True
		new_todo.insert()


@frappe.whitelist()
@sales_user_only
def allocate_prospects(
	assigned_to: str,
	contacts: Any,
	allocation_date: str | None = None,
	force: bool | int = False,
) -> dict[str, Any]:
	"""Assign prospects/contacts to a user for a given date.

	Only Admins can perform allocations. Duplicate allocation for the same user
	on the same date is prevented unless force=True.
	"""
	if not is_admin_user():
		frappe.throw(_("Only Admin can allocate prospects to users."), frappe.PermissionError)

	if not assigned_to:
		frappe.throw(_("Please select a user to assign."))

	if not frappe.db.exists("User", assigned_to):
		frappe.throw(_("Selected user {0} does not exist.").format(assigned_to))

	alloc_date = allocation_date or frappe.utils.today()

	if isinstance(contacts, str):
		try:
			contacts = json.loads(contacts)
		except Exception:
			contacts = [c.strip() for c in contacts.split(",") if c.strip()]

	if not contacts:
		frappe.throw(_("Please select at least one prospect to allocate."))

	# Duplicate prevention
	existing_allocated = set(
		frappe.get_all(
			"CRM Daily Allocation",
			filters={
				"assigned_to": assigned_to,
				"allocation_date": alloc_date,
				"contact": ["in", contacts],
			},
			pluck="contact",
		)
	)

	allocated = []
	skipped = []

	current_admin = frappe.session.user

	for c_id in contacts:
		if c_id in existing_allocated and not force:
			skipped.append(c_id)
			continue

		if not frappe.db.exists("Contact", c_id):
			continue

		alloc_doc = sync_contact_daily_allocation(
			contact_name=c_id,
			assigned_to=assigned_to,
			allocated_by=current_admin,
			allocation_date=alloc_date,
			status="To Do",
		)
		sync_contact_assignment_to_user(c_id, assigned_to)

		allocated.append(
			{
				"name": alloc_doc.name,
				"contact": c_id,
				"contact_name": alloc_doc.contact_name,
				"country": alloc_doc.country or "Not Available",
				"timezone": format_timezone_label(alloc_doc.timezone, alloc_doc.country),
				"assigned_to": assigned_to,
				"allocation_date": str(alloc_date),
			}
		)

	frappe.db.commit()

	return {
		"success": True,
		"allocated_count": len(allocated),
		"skipped_count": len(skipped),
		"allocated": allocated,
		"skipped": skipped,
		"message": _("Successfully allocated {0} prospect(s) to {1} for {2}.").format(
			len(allocated),
			frappe.db.get_value("User", assigned_to, "full_name") or assigned_to,
			alloc_date,
		),
	}


@frappe.whitelist()
@sales_user_only
def update_task_status(
	task_name: str | int,
	status: str,
	notes: str | None = None,
	follow_up_date: str | None = None,
) -> dict[str, Any]:
	"""Update task status and notes.

	Users can update only their own tasks.
	Users cannot alter assigned_to or allocation_date.
	"""
	if not frappe.db.exists("CRM Daily Allocation", task_name):
		frappe.throw(_("Task {0} not found.").format(task_name), frappe.DoesNotExistError)

	doc = frappe.get_doc("CRM Daily Allocation", task_name)
	current_user = frappe.session.user
	is_admin = is_admin_user(current_user)

	if not is_admin and doc.assigned_to != current_user:
		frappe.throw(
			_("Permission denied. You can only update your own assigned tasks."), frappe.PermissionError
		)

	allowed_statuses = set(VALID_STATUSES) | set(LEGACY_STATUSES)
	if status not in allowed_statuses:
		frappe.throw(_("Invalid status {0}. Allowed: {1}").format(status, ", ".join(VALID_STATUSES)))

	doc.status = status
	if notes is not None:
		doc.notes = notes
	if follow_up_date is not None:
		doc.follow_up_date = follow_up_date or None

	doc.flags.ignore_permissions = True
	doc.save()
	frappe.db.commit()

	return {
		"success": True,
		"name": doc.name,
		"status": doc.status,
		"notes": doc.notes,
		"follow_up_date": str(doc.follow_up_date) if doc.follow_up_date else "",
	}


@frappe.whitelist()
@sales_user_only
def reassign_task(
	task_name: str | int,
	new_user: str,
	new_date: str | None = None,
) -> dict[str, Any]:
	"""Reassign a task to another user or date (Admin only)."""
	if not is_admin_user():
		frappe.throw(_("Only Admin can reassign tasks."), frappe.PermissionError)

	if not frappe.db.exists("CRM Daily Allocation", task_name):
		frappe.throw(_("Task {0} not found.").format(task_name), frappe.DoesNotExistError)

	if not frappe.db.exists("User", new_user):
		frappe.throw(_("User {0} does not exist.").format(new_user))

	doc = frappe.get_doc("CRM Daily Allocation", task_name)
	doc.assigned_to = new_user
	if new_date:
		doc.allocation_date = new_date

	doc.flags.ignore_permissions = True
	doc.save()

	# Synchronize Contact assignment
	if doc.contact and frappe.db.exists("Contact", doc.contact):
		sync_contact_assignment_to_user(doc.contact, new_user)

	frappe.db.commit()

	try:
		frappe.publish_realtime(
			"crm_tasks_updated",
			{"user": new_user, "task_id": doc.name, "contact": doc.contact},
			after_commit=True,
		)
	except Exception:
		pass

	return {
		"success": True,
		"name": doc.name,
		"assigned_to": doc.assigned_to,
		"allocation_date": str(doc.allocation_date),
	}


@frappe.whitelist()
@sales_user_only
def delete_allocation(task_name: str | int) -> dict[str, Any]:
	"""Delete an allocation record (Admin only)."""
	if not is_admin_user():
		frappe.throw(_("Only Admin can delete allocations."), frappe.PermissionError)

	if not frappe.db.exists("CRM Daily Allocation", task_name):
		frappe.throw(_("Task {0} not found.").format(task_name), frappe.DoesNotExistError)

	contact_name = frappe.db.get_value("CRM Daily Allocation", task_name, "contact")
	frappe.delete_doc("CRM Daily Allocation", task_name, force=True, ignore_permissions=True)
	if contact_name and frappe.db.exists("Contact", contact_name):
		from frappe.desk.form import assign_to

		try:
			assign_to.clear("Contact", contact_name, ignore_permissions=True)
		except Exception:
			pass
		frappe.db.set_value("Contact", contact_name, "_assign", None, update_modified=False)

	frappe.db.commit()
	try:
		frappe.publish_realtime("crm_tasks_updated", {"cleared": True}, after_commit=True)
	except Exception:
		pass

	return {"success": True, "message": _("Allocation removed.")}


@frappe.whitelist()
@sales_user_only
def get_available_contacts(
	search: str | None = None,
	allocation_date: str | None = None,
	assigned_to: str | None = None,
) -> list[dict[str, Any]]:
	"""Return real CRM contacts/prospects available for allocation (Admin only).

	Filters out system user contacts, dropped contacts, and provides allocation status.
	"""
	if not is_admin_user():
		frappe.throw(_("Only Admin can view available prospects."), frappe.PermissionError)

	alloc_date = allocation_date or frappe.utils.today()

	# Find contacts already allocated on alloc_date
	allocated_query = frappe.get_all(
		"CRM Daily Allocation",
		filters={"allocation_date": alloc_date},
		fields=["contact", "assigned_to"],
	)
	allocated_map = {row.contact: row.assigned_to for row in allocated_query}

	# Query contacts (exclude internal system user contacts and dropped contacts)
	contacts = frappe.db.sql(
		"""
		SELECT name, first_name, last_name, full_name, company_name, email_id, mobile_no, user
		FROM `tabContact`
		WHERE (custom_is_dropped = 0 OR custom_is_dropped IS NULL)
		  AND (user IS NULL OR user = '')
		ORDER BY creation desc
		LIMIT 200
	""",
		as_dict=True,
	)

	results = []
	search_lower = search.lower().strip() if search else None

	for c in contacts:
		full_name = c.full_name or f"{c.first_name or ''} {c.last_name or ''}".strip() or c.name

		if search_lower:
			fields_to_search = [
				full_name,
				c.first_name or "",
				c.last_name or "",
				c.company_name or "",
				c.email_id or "",
				c.mobile_no or "",
			]
			if not any(search_lower in f.lower() for f in fields_to_search):
				continue

		allocated_user = allocated_map.get(c.name)
		allocated_user_name = (
			frappe.db.get_value("User", allocated_user, "full_name") if allocated_user else None
		)

		results.append(
			{
				"name": c.name,
				"full_name": full_name,
				"organization": c.company_name or "",
				"email": c.email_id or "",
				"mobile_no": c.mobile_no or "",
				"is_allocated": bool(allocated_user),
				"allocated_to": allocated_user,
				"allocated_to_name": allocated_user_name,
				"is_allocated_to_target": (allocated_user == assigned_to) if assigned_to else False,
			}
		)

	return results


@frappe.whitelist()
@sales_user_only
def get_assignable_users() -> list[dict[str, Any]]:
	"""Return active CRM users eligible to receive daily task allocations."""
	# Fetch all users with CRM roles
	from crm.api.session import CRM_ALLOWED_ROLES

	user_names = frappe.get_all(
		"Has Role",
		filters={"parenttype": "User", "role": ["in", CRM_ALLOWED_ROLES]},
		pluck="parent",
		distinct=True,
	)

	users = frappe.get_all(
		"User",
		filters={"name": ["in", list(user_names)], "enabled": 1, "user_type": "System User"},
		fields=["name", "full_name", "email", "user_image"],
		order_by="full_name asc",
	)

	# Clean & ensure non-null full names
	result = []
	for u in users:
		result.append(
			{
				"name": u.name,
				"full_name": u.full_name or u.name.split("@")[0],
				"email": u.email or u.name,
				"user_image": u.user_image,
			}
		)

	return result


# ==============================================================================
# PROSPECT & LEAD LINKING HELPERS
# ==============================================================================


def resolve_lead_for_contact(contact_name: str) -> str | None:
	"""Retrieve or locate the corresponding CRM Lead name for a given Contact."""
	if not contact_name or not frappe.db.exists("Contact", contact_name):
		return None

	c_doc = frappe.get_doc("Contact", contact_name)

	# 0. Check Dynamic Links
	for link in getattr(c_doc, "links", []) or []:
		if link.link_doctype == "CRM Lead" and frappe.db.exists("CRM Lead", link.link_name):
			return link.link_name

	# 1. Search by email address
	emails = [c_doc.email_id] if getattr(c_doc, "email_id", None) else []
	if getattr(c_doc, "email_ids", None):
		emails.extend([e.email_id for e in c_doc.email_ids if e.email_id])
	for em in emails:
		if em:
			lead_name = frappe.db.get_value("CRM Lead", {"email": em}, "name")
			if lead_name:
				return lead_name

	# 2. Search by mobile/phone number
	phones = [c_doc.mobile_no, c_doc.phone]
	if c_doc.phone_nos:
		phones.extend([p.phone for p in c_doc.phone_nos if p.phone])
	for ph in phones:
		if ph:
			lead_name = frappe.db.get_value("CRM Lead", {"mobile_no": ph}, "name") or frappe.db.get_value(
				"CRM Lead", {"phone": ph}, "name"
			)
			if lead_name:
				return lead_name

	# 3. Search by name & organization
	filters = {}
	if c_doc.first_name:
		filters["first_name"] = c_doc.first_name
	if c_doc.last_name:
		filters["last_name"] = c_doc.last_name
	if c_doc.company_name:
		filters["organization"] = c_doc.company_name
	if filters:
		lead_name = frappe.db.get_value("CRM Lead", filters, "name")
		if lead_name:
			return lead_name

	return None


# ==============================================================================
# AUTOMATIC WORKFLOW: TO DO -> IN PROGRESS ON OUTGOING EMAIL / COMPLETED CALL
# ==============================================================================


def check_and_advance_task_to_in_progress(
	contact: str | None = None,
	lead: str | None = None,
	email: str | None = None,
	phone: str | None = None,
):
	"""Automatically transition an allocated task from 'To Do' to 'In Progress' upon activity.

	Triggers ONLY for:
	- Successfully sent outgoing email.
	- Successfully completed phone call.

	CRITICAL RULES:
	- If the task is currently 'To Do', transition to 'In Progress'.
	- If the task is already 'In Progress', 'Completed', 'Callback', 'Follow up', or 'Not Interested',
	  do NOT overwrite that status automatically.
	- Opening/viewing contact details does NOT trigger this transition.
	"""
	if not (contact or lead or email or phone):
		return

	contact_names = set()
	if contact:
		contact_names.add(contact)

	# If lead provided, find linked contact name & contact details
	if lead and frappe.db.exists("CRM Lead", lead):
		lead_doc = frappe.get_doc("CRM Lead", lead)
		if lead_doc.email and not email:
			email = lead_doc.email
		if lead_doc.mobile_no and not phone:
			phone = lead_doc.mobile_no

	if email:
		c_by_email = frappe.db.get_value(
			"Contact Email", {"email_id": email}, "parent"
		) or frappe.db.get_value("Contact", {"email_id": email}, "name")
		if c_by_email:
			contact_names.add(c_by_email)

	if phone:
		c_by_phone = frappe.db.get_value("Contact Phone", {"phone": phone}, "parent") or frappe.db.get_value(
			"Contact", {"mobile_no": phone}, "name"
		)
		if c_by_phone:
			contact_names.add(c_by_phone)

	matching_tasks = []

	if contact_names:
		matching_tasks = frappe.get_all(
			"CRM Daily Allocation",
			filters={"contact": ["in", list(contact_names)], "status": "To Do"},
			fields=["name", "contact", "status"],
		)

	if not matching_tasks and email:
		matching_tasks = frappe.get_all(
			"CRM Daily Allocation",
			filters={"email": email, "status": "To Do"},
			fields=["name", "contact", "status"],
		)

	if not matching_tasks and phone:
		matching_tasks = frappe.get_all(
			"CRM Daily Allocation",
			filters={"mobile_no": phone, "status": "To Do"},
			fields=["name", "contact", "status"],
		)

	for t in matching_tasks:
		frappe.db.set_value("CRM Daily Allocation", t["name"], "status", "In Progress")


def on_call_log_update(doc, method=None):
	"""Doc event hook for CRM Call Log: when a call is completed, advance To Do to In Progress."""
	if getattr(doc, "status", None) == "Completed":
		contact_ref = doc.reference_docname if doc.reference_doctype == "Contact" else None
		lead_ref = doc.reference_docname if doc.reference_doctype == "CRM Lead" else None
		phone_val = getattr(doc, "to", None) or getattr(doc, "from", None)
		check_and_advance_task_to_in_progress(contact=contact_ref, lead=lead_ref, phone=phone_val)


# ==============================================================================
# BULK ACTIONS BACKEND APIS
# ==============================================================================

PROSPECT_LEAD_STATUSES = ["New", "Contacted", "Nurture", "Qualified", "Converted", "Unqualified", "Junk"]


@frappe.whitelist()
@sales_user_only
def change_prospect_status(
	doctype: str,
	names: Any,
	status: str,
) -> dict[str, Any]:
	"""Bulk change Prospect/CRM Lead status for selected Contacts, Leads, or Tasks.

	This changes the CRM Lead record status (New, Contacted, Nurture, Qualified, Converted,
	Unqualified, Junk), NOT the My Task workflow status.
	"""
	if status not in PROSPECT_LEAD_STATUSES:
		frappe.throw(
			_("Invalid CRM Lead Status '{0}'. Allowed: {1}").format(status, ", ".join(PROSPECT_LEAD_STATUSES))
		)

	if isinstance(names, str):
		try:
			names = json.loads(names)
		except Exception:
			names = [n.strip() for n in names.split(",") if n.strip()]

	if not names:
		frappe.throw(_("Please select at least one record to update."))

	updated = 0
	skipped = 0
	errors = []

	for name in names:
		lead_name = None

		if doctype == "CRM Lead":
			lead_name = name
		elif doctype == "Contact":
			lead_name = resolve_lead_for_contact(name)
		elif doctype == "CRM Daily Allocation":
			task_doc = frappe.db.get_value(
				"CRM Daily Allocation", name, ["contact", "email", "mobile_no"], as_dict=True
			)
			if task_doc:
				lead_name = resolve_lead_for_contact(task_doc.contact)
				if not lead_name and task_doc.email:
					lead_name = frappe.db.get_value("CRM Lead", {"email": task_doc.email}, "name")

		if lead_name and frappe.db.exists("CRM Lead", lead_name):
			try:
				lead_doc = frappe.get_doc("CRM Lead", lead_name)
				lead_doc.status = status
				status_type = frappe.get_cached_value("CRM Lead Status", status, "type")
				if status == "Converted":
					lead_doc.converted = 1
				else:
					lead_doc.converted = 0

				if status_type == "Lost" and not lead_doc.lost_reason:
					# Default lost reason so validation passes
					default_reason = frappe.db.get_value(
						"CRM Lost Reason", {"name": "Poor Fit"}, "name"
					) or frappe.db.get_value("CRM Lost Reason", {}, "name")
					if default_reason:
						lead_doc.lost_reason = default_reason
				elif status_type != "Lost":
					lead_doc.lost_reason = None
					lead_doc.lost_notes = None

				lead_doc.flags.ignore_permissions = True
				lead_doc.save()
				updated += 1
			except Exception as e:
				errors.append(f"{name}: {e!s}")
		else:
			skipped += 1
			errors.append(f"{name}: No linked CRM Lead record found")

	frappe.db.commit()

	return {
		"success": True,
		"updated": updated,
		"skipped": skipped,
		"errors": errors,
		"status": status,
		"message": _("Updated CRM Lead status to '{0}' for {1} prospect(s).").format(status, updated),
	}


@frappe.whitelist()
@sales_user_only
def bulk_convert_to_deal(
	doctype: str,
	names: Any,
) -> dict[str, Any]:
	"""Convert selected Contacts, Leads, or Tasks into CRM Deals."""
	if isinstance(names, str):
		try:
			names = json.loads(names)
		except Exception:
			names = [n.strip() for n in names.split(",") if n.strip()]

	if not names:
		frappe.throw(_("Please select at least one record to convert."))

	from crm.fcrm.doctype.crm_lead.crm_lead import convert_to_deal

	converted = []
	errors = []

	for item in names:
		lead_name = None
		contact_name = None

		if doctype == "CRM Lead":
			lead_name = item
		elif doctype == "Contact":
			contact_name = item
			lead_name = resolve_lead_for_contact(item)
		elif doctype == "CRM Daily Allocation":
			task_data = frappe.db.get_value("CRM Daily Allocation", item, ["contact", "email"], as_dict=True)
			if task_data:
				contact_name = task_data.contact
				lead_name = resolve_lead_for_contact(contact_name)
				if not lead_name and task_data.email:
					lead_name = frappe.db.get_value("CRM Lead", {"email": task_data.email}, "name")

		# If Contact exists without lead, create a lead so standard convert_to_deal works
		if not lead_name and contact_name and frappe.db.exists("Contact", contact_name):
			c_doc = frappe.get_doc("Contact", contact_name)
			new_lead = frappe.new_doc("CRM Lead")
			new_lead.first_name = c_doc.first_name or contact_name
			new_lead.last_name = c_doc.last_name or ""
			new_lead.email = c_doc.email_id or (c_doc.email_ids[0].email_id if c_doc.email_ids else "")
			new_lead.mobile_no = c_doc.mobile_no or (c_doc.phone_nos[0].phone if c_doc.phone_nos else "")
			new_lead.organization = c_doc.company_name or ""
			new_lead.status = "Qualified"
			new_lead.flags.ignore_permissions = True
			new_lead.insert()
			lead_name = new_lead.name

		if lead_name and frappe.db.exists("CRM Lead", lead_name):
			try:
				deal_doc = convert_to_deal(
					lead=lead_name, existing_contact=contact_name, if_converted="Create"
				)
				converted.append(
					{
						"item": item,
						"lead": lead_name,
						"deal": getattr(deal_doc, "name", str(deal_doc)),
					}
				)
			except Exception as e:
				errors.append(f"{item}: {e!s}")
		else:
			errors.append(f"{item}: Unable to identify or create Lead for conversion")

	frappe.db.commit()

	return {
		"success": True,
		"converted": len(converted),
		"deals": converted,
		"errors": errors,
		"message": _("Successfully converted {0} record(s) to deal(s).").format(len(converted)),
	}


@frappe.whitelist()
@sales_user_only
def bulk_reassign_tasks(
	tasks: Any,
	new_user: str,
	new_date: str | None = None,
) -> dict[str, Any]:
	"""Reassign multiple tasks to another user (Admin only)."""
	if not is_admin_user():
		frappe.throw(_("Permission denied. Only Admin can assign or reassign tasks."), frappe.PermissionError)

	if not frappe.db.exists("User", new_user):
		frappe.throw(_("Target user {0} does not exist.").format(new_user))

	if isinstance(tasks, str):
		try:
			tasks = json.loads(tasks)
		except Exception:
			tasks = [t.strip() for t in tasks.split(",") if t.strip()]

	updated = 0
	for t_id in tasks:
		if frappe.db.exists("CRM Daily Allocation", t_id):
			doc = frappe.get_doc("CRM Daily Allocation", t_id)
			doc.assigned_to = new_user
			if new_date:
				doc.allocation_date = new_date
			doc.flags.ignore_permissions = True
			doc.save()
			if doc.contact:
				sync_contact_assignment_to_user(doc.contact, new_user)
			updated += 1

	frappe.db.commit()
	try:
		frappe.publish_realtime(
			"crm_tasks_updated",
			{"user": new_user, "updated": updated},
			after_commit=True,
		)
	except Exception:
		pass

	return {
		"success": True,
		"updated": updated,
		"message": _("Reassigned {0} task(s) to {1}.").format(updated, new_user),
	}


@frappe.whitelist()
@sales_user_only
def bulk_clear_task_assignments(tasks: Any) -> dict[str, Any]:
	"""Clear task allocations for selected tasks (Admin only)."""
	if not is_admin_user():
		frappe.throw(_("Permission denied. Only Admin can clear task assignments."), frappe.PermissionError)

	if isinstance(tasks, str):
		try:
			tasks = json.loads(tasks)
		except Exception:
			tasks = [t.strip() for t in tasks.split(",") if t.strip()]

	cleared = 0
	for t_id in tasks:
		if frappe.db.exists("CRM Daily Allocation", t_id):
			contact_name = frappe.db.get_value("CRM Daily Allocation", t_id, "contact")
			frappe.delete_doc("CRM Daily Allocation", t_id, force=True, ignore_permissions=True)
			if contact_name and frappe.db.exists("Contact", contact_name):
				from frappe.desk.form import assign_to

				try:
					assign_to.clear("Contact", contact_name, ignore_permissions=True)
				except Exception:
					pass
				frappe.db.set_value("Contact", contact_name, "_assign", None, update_modified=False)
			cleared += 1

	frappe.db.commit()
	try:
		frappe.publish_realtime("crm_tasks_updated", {"cleared": cleared}, after_commit=True)
	except Exception:
		pass

	return {
		"success": True,
		"cleared": cleared,
		"message": _("Cleared assignment for {0} task(s).").format(cleared),
	}


@frappe.whitelist()
@sales_user_only
def bulk_delete_tasks(tasks: Any) -> dict[str, Any]:
	"""Delete selected task allocations (Admin only)."""
	from crm.api.security import is_admin_only

	if not is_admin_only():
		frappe.throw(_("Permission denied. Only Administrator can delete tasks."), frappe.PermissionError)

	if isinstance(tasks, str):
		try:
			tasks = json.loads(tasks)
		except Exception:
			tasks = [t.strip() for t in tasks.split(",") if t.strip()]

	deleted = 0
	for t_id in tasks:
		if frappe.db.exists("CRM Daily Allocation", t_id):
			contact_name = frappe.db.get_value("CRM Daily Allocation", t_id, "contact")
			frappe.delete_doc("CRM Daily Allocation", t_id, force=True, ignore_permissions=True)
			if contact_name and frappe.db.exists("Contact", contact_name):
				from frappe.desk.form import assign_to

				try:
					assign_to.clear("Contact", contact_name, ignore_permissions=True)
				except Exception:
					pass
				frappe.db.set_value("Contact", contact_name, "_assign", None, update_modified=False)
			deleted += 1

	frappe.db.commit()
	try:
		frappe.publish_realtime("crm_tasks_updated", {"deleted": deleted}, after_commit=True)
	except Exception:
		pass

	return {"success": True, "deleted": deleted, "message": _("Deleted {0} task(s).").format(deleted)}


@frappe.whitelist()
@sales_user_only
def get_task_for_contact(contact: str, task_name: str | None = None) -> dict[str, Any] | None:
	"""Fetch active task details for a given contact and current session user."""
	current_user = frappe.session.user
	is_admin = is_admin_user(current_user)

	if task_name and frappe.db.exists("CRM Daily Allocation", task_name):
		task = frappe.get_doc("CRM Daily Allocation", task_name)
		if is_admin or task.assigned_to == current_user:
			c_val = task.country
			if not c_val or c_val in ("Not Available", "—"):
				c_val = resolve_country_for_contact(task.contact, task.organization)
			display_country = c_val or "Not Available"

			tz_val = task.timezone
			if not tz_val or tz_val in ("Not Available", "—"):
				c_tz = (
					frappe.db.get_value("Contact", task.contact, "custom_timezone") if task.contact else None
				)
				if c_tz and str(c_tz).strip() and str(c_tz).strip() not in ("Not Available", "—"):
					tz_val = str(c_tz).strip()
				else:
					tz_val = (
						get_timezone_for_country(display_country)
						if (display_country and display_country != "Not Available")
						else "Not Available"
					)
			display_timezone = format_timezone_label(tz_val, display_country)

			iana_tz = tz_val if is_valid_iana(tz_val) else ""
			if not iana_tz and display_country and display_country != "Not Available":
				country_tz = get_timezone_for_country(display_country)
				if is_valid_iana(country_tz):
					iana_tz = country_tz

			return {
				"name": str(task.name),
				"contact": task.contact,
				"contact_name": task.contact_name or task.contact,
				"organization": task.organization or "",
				"status": task.status or "To Do",
				"assigned_to": task.assigned_to,
				"assigned_to_name": frappe.db.get_value("User", task.assigned_to, "full_name")
				or task.assigned_to,
				"allocated_by": task.allocated_by,
				"allocated_by_name": frappe.db.get_value("User", task.allocated_by, "full_name")
				or task.allocated_by,
				"allocation_date": str(task.allocation_date),
				"notes": task.notes or "",
				"follow_up_date": str(task.follow_up_date) if task.follow_up_date else "",
				"country": display_country,
				"timezone": display_timezone,
				"raw_timezone": iana_tz or tz_val or "",
				"iana_timezone": iana_tz or "",
			}

	filters = {"contact": contact}
	if not is_admin:
		filters["assigned_to"] = current_user

	tasks = frappe.get_all(
		"CRM Daily Allocation",
		filters=filters,
		fields=[
			"name",
			"contact",
			"contact_name",
			"organization",
			"status",
			"assigned_to",
			"allocated_by",
			"allocation_date",
			"notes",
			"follow_up_date",
			"country",
			"timezone",
		],
		order_by="allocation_date desc, creation desc",
		limit=1,
	)
	if tasks:
		t = tasks[0]
		c_val = t.country
		if not c_val or c_val in ("Not Available", "—"):
			c_val = resolve_country_for_contact(t.contact, t.organization)
		display_country = c_val or "Not Available"

		tz_val = t.timezone
		if not tz_val or tz_val in ("Not Available", "—"):
			c_tz = frappe.db.get_value("Contact", t.contact, "custom_timezone") if t.contact else None
			if c_tz and str(c_tz).strip() and str(c_tz).strip() not in ("Not Available", "—"):
				tz_val = str(c_tz).strip()
			else:
				tz_val = (
					get_timezone_for_country(display_country)
					if (display_country and display_country != "Not Available")
					else "Not Available"
				)
		display_timezone = format_timezone_label(tz_val, display_country)

		iana_tz = tz_val if is_valid_iana(tz_val) else ""
		if not iana_tz and display_country and display_country != "Not Available":
			country_tz = get_timezone_for_country(display_country)
			if is_valid_iana(country_tz):
				iana_tz = country_tz

		return {
			"name": str(t.name),
			"contact": t.contact,
			"contact_name": t.contact_name or t.contact,
			"organization": t.organization or "",
			"status": t.status or "To Do",
			"assigned_to": t.assigned_to,
			"assigned_to_name": frappe.db.get_value("User", t.assigned_to, "full_name") or t.assigned_to,
			"allocated_by": t.allocated_by,
			"allocated_by_name": frappe.db.get_value("User", t.allocated_by, "full_name") or t.allocated_by,
			"allocation_date": str(t.allocation_date),
			"notes": t.notes or "",
			"follow_up_date": str(t.follow_up_date) if t.follow_up_date else "",
			"country": display_country,
			"timezone": display_timezone,
			"raw_timezone": iana_tz or tz_val or "",
			"iana_timezone": iana_tz or "",
		}
	return None


@frappe.whitelist()
@sales_user_only
def get_email_templates(search: str | None = None) -> list[dict[str, Any]]:
	"""Fetch enabled email templates for composer selection."""
	import re

	filters = {"enabled": 1}
	templates = frappe.get_all(
		"Email Template",
		filters=filters,
		fields=["name", "subject", "response", "response_html", "use_html", "modified"],
		order_by="modified desc",
	)

	search_lower = (search or "").strip().lower()
	results = []

	for t in templates:
		subj = t.subject or ""
		body = t.response_html or t.response or ""
		clean_preview = re.sub(r"<[^>]+>", " ", body).strip()
		clean_preview = " ".join(clean_preview.split())[:140]

		if search_lower:
			if (
				search_lower not in t.name.lower()
				and search_lower not in subj.lower()
				and search_lower not in clean_preview.lower()
			):
				continue

		results.append(
			{
				"name": t.name,
				"subject": subj,
				"preview": clean_preview,
				"response": body,
			}
		)

	return results


def is_branded_template(html: str) -> bool:
	if not html:
		return False
	return "body-pad" in html or ("Smrikaam Technologies" in html and "email-shell" in html)


def get_clean_user_signature(user_email: str | None = None) -> str:
	"""Retrieve sender's configured HTML signature, safely isolating the signature table and removing raw HTML, code blocks, or comments."""
	import html

	from bs4 import BeautifulSoup

	if not user_email:
		user_email = frappe.session.user

	raw_sig = None
	if user_email and frappe.db.exists("User", user_email):
		raw_sig = frappe.db.get_value("User", user_email, "email_signature")

	if not raw_sig:
		raw_sig = frappe.db.get_value(
			"Email Account",
			{"default_outgoing": 1, "add_signature": 1},
			"signature",
		)

	if not raw_sig:
		return ""

	soup = BeautifulSoup(raw_sig, "html.parser")
	code_blocks = soup.find_all("div", class_="ql-code-block")
	if code_blocks:
		extracted = "\n".join([b.get_text() for b in code_blocks])
	else:
		ql_editor = soup.find("div", class_="ql-editor")
		if ql_editor:
			extracted = "".join(str(c) for c in ql_editor.contents)
		else:
			extracted = raw_sig

	extracted = extracted.replace("\xa0", " ").strip()

	# If raw HTML tags were saved as escaped entities (&lt;table...)
	if "&lt;table" in extracted.lower() and "<table" not in extracted.lower():
		extracted = html.unescape(extracted)

	sig_soup = BeautifulSoup(extracted, "html.parser")

	# Target the exact signature table (avoiding outer containers, comments, pre blocks, or trailing raw code)
	target_table = (
		sig_soup.find("table", class_="signature-shell")
		or sig_soup.find("table", width="900")
		or sig_soup.find("table", style=lambda s: s and ("900px" in s or "max-width" in s))
		or sig_soup.find("table")
	)

	if target_table:
		style_tag = ""
		found_style = sig_soup.find("style")
		if found_style and ".signature-shell" in str(found_style):
			css_text = found_style.get_text()
			media_queries = re.findall(r"@media[^{]+\{(?:[^{}]*\{[^{}]*\})*[\s\r\n]*\}", css_text, re.DOTALL)
			if media_queries:
				style_tag = f"<style>{''.join(media_queries)}</style>"

		table_str = str(target_table)
		# Normalize whitespace between tags to prevent inter-tag newline expansion in email clients/editors
		table_str = re.sub(r">\s*\n\s*<", "><", table_str)
		return f"{style_tag}{table_str}".strip()

	# Plain text signature without tables
	if not any(
		token in extracted.lower()
		for token in ["<table", "&lt;table", '<div class="ql-code-block"', "<!doctype"]
	):
		clean_text = sig_soup.get_text().strip()
		if clean_text:
			return f"<p>{clean_text.replace(chr(10), '<br>')}</p>"

	# Valid signature table could not be safely extracted from raw markup: do not leak raw source code
	frappe.logger("crm").warning(f"Could not extract a valid clean email signature for user {user_email}")
	return ""


def append_signature_to_email_content(content: str, signature_html: str) -> str:
	"""Append user HTML signature cleanly immediately below the body once, without duplicate signoffs."""
	if not content or not signature_html:
		return content

	# If this is a branded template layout containing a placeholder signature block
	sig_placeholder_pattern = re.compile(
		r"<!-- SIGNATURE AND CTA -->.*?(?=<!-- FOOTER -->)",
		re.DOTALL | re.IGNORECASE,
	)
	if sig_placeholder_pattern.search(content):
		replacement = (
			"<!-- SIGNATURE -->\n"
			'<tr><td align="left" bgcolor="#ffffff" style="background:#ffffff;padding:0 0 20px 0;">\n'
			f"{signature_html}\n"
			"</td></tr>\n\n"
		)
		return sig_placeholder_pattern.sub(replacement, content)

	# Avoid duplicate insertion
	if (
		"signature-shell" in content
		or "<!-- SIGNATURE -->" in content
		or "#050505" in content
		or (signature_html and signature_html[:60] in content)
		or (signature_html and signature_html[-60:] in content)
	):
		return content

	# Non-branded email: append immediately below content
	return f"{content}<br><br>{signature_html}"


def clean_outgoing_communication(doc, method=None):
	"""Lifecycle hook on Communication validate:
	1. For outgoing CRM emails, ensure Frappe Core never re-appends raw Quill code block signature.
	2. Safeguard: if any raw Quill code block or escaped source code exists in content, strip it.
	"""
	if getattr(doc, "sent_or_received", "") == "Sent":
		is_crm_doc = getattr(doc, "reference_doctype", "") in [
			"Contact",
			"CRM Lead",
			"CRM Organization",
			"CRM Deal",
			"CRM Daily Allocation",
		]
		has_banner = doc.content and (
			"SMRIKAAM TECHNOLOGIES" in doc.content
			or "signature-shell" in doc.content
			or "#050505" in doc.content
		)
		if is_crm_doc or has_banner:
			doc.flags.skip_add_signature = True

		if doc.content and ("ql-code-block" in doc.content or "ql-code-block-container" in doc.content):
			from bs4 import BeautifulSoup

			soup = BeautifulSoup(doc.content, "html.parser")
			for tag in soup.find_all(
				["pre", "div"],
				class_=lambda c: c and ("ql-code-block" in c or "ql-code-block-container" in c),
			):
				tag.decompose()
			for sig_p in soup.find_all("p", class_="signature"):
				if not sig_p.get_text().strip() or not sig_p.find_all("table"):
					sig_p.decompose()
			doc.content = str(soup).strip()


def get_branded_template_shell(template_name: str = "Demo"):
	if not frappe.db.exists("Email Template", template_name):
		return None, None
	t = frappe.get_doc("Email Template", template_name)
	raw = t.response_html or t.response or ""
	m = re.search(
		r'(.*?<td class="body-pad"[^>]*>)(.*?)(</td>\s*</tr>\s*</table>\s*</td>\s*</tr>\s*<!-- SIGNATURE AND CTA -->.*)',
		raw,
		re.DOTALL | re.IGNORECASE,
	)
	if m:
		return m.group(1), m.group(3)
	return None, None


def wrap_in_branded_template(body_html: str, template_name: str = "Demo") -> str:
	if not body_html:
		return body_html
	if "<!doctype html" in body_html.lower() or "<html" in body_html.lower():
		return body_html
	prefix, suffix = get_branded_template_shell(template_name)
	if not prefix or not suffix:
		return body_html
	return f"{prefix}\n{body_html.strip()}\n{suffix}"


@frappe.whitelist()
@sales_user_only
def render_email_template(template_name: str, contact: str | None = None) -> dict[str, Any]:
	"""Render email template with personalization variables for the given contact/prospect."""
	import re

	if not frappe.db.exists("Email Template", template_name):
		frappe.throw(_("Email Template '{0}' not found.").format(template_name), frappe.DoesNotExistError)

	template = frappe.get_doc("Email Template", template_name)
	contact_doc = (
		frappe.get_doc("Contact", contact) if (contact and frappe.db.exists("Contact", contact)) else None
	)

	if contact_doc:
		doc_dict = contact_doc.as_dict()
		first_name = doc_dict.get("first_name") or (doc_dict.get("full_name") or "").split(" ")[0] or ""
		last_name = doc_dict.get("last_name") or ""
		full_name = doc_dict.get("full_name") or f"{first_name} {last_name}".strip() or "there"
		org_name = doc_dict.get("company_name") or ""
		email_addr = doc_dict.get("email_id") or ""
		phone_no = doc_dict.get("mobile_no") or ""
	else:
		first_name = "Alex"
		last_name = "Morgan"
		full_name = "Alex Morgan"
		org_name = "Acme Corp"
		email_addr = "alex.morgan@example.com"
		phone_no = "+1 555-0199"
		doc_dict = {
			"first_name": first_name,
			"last_name": last_name,
			"full_name": full_name,
			"company_name": org_name,
			"organization": org_name,
			"email_id": email_addr,
			"mobile_no": phone_no,
		}

	doc_dict["first_name"] = first_name
	doc_dict["last_name"] = last_name
	doc_dict["full_name"] = full_name
	doc_dict["organization"] = org_name
	doc_dict["prospect_name"] = full_name
	doc_dict["company_name"] = org_name

	context = {
		"doc": doc_dict,
		"first_name": first_name,
		"last_name": last_name,
		"full_name": full_name,
		"organization": org_name,
		"company_name": org_name,
		"prospect_name": full_name,
		"email": email_addr,
		"mobile_no": phone_no,
	}

	try:
		rendered_subject = frappe.render_template(template.subject or "", context)
	except Exception:
		rendered_subject = template.subject or ""

	raw_body = template.response_html or template.response or ""
	is_branded = is_branded_template(raw_body)
	body_content = ""

	if is_branded:
		# Clean default body for visual WYSIWYG editor (no raw table code)
		body_content = (
			"<p><strong>Hi {{ first_name }},</strong></p>\n"
			"<p>Greetings!</p>\n"
			"<p>Facing challenges with manual inspections, forecasting, or unexpected equipment issues?</p>\n"
			"<p>We assist businesses with AI solutions for predictive monitoring, computer vision, forecasting, and smarter decision-making.</p>\n"
			"<p>Could we schedule a brief virtual meeting to showcase how this could fit your operations?</p>"
		)
		full_preview = wrap_in_branded_template(body_content, template_name)
		sig_html = get_clean_user_signature(frappe.session.user)
		full_preview = append_signature_to_email_content(full_preview, sig_html)
		try:
			rendered_body = frappe.render_template(full_preview, context)
		except Exception:
			rendered_body = full_preview
	else:
		body_content = raw_body
		sig_html = get_clean_user_signature(frappe.session.user)
		full_preview = append_signature_to_email_content(raw_body, sig_html)
		try:
			rendered_body = frappe.render_template(full_preview, context)
		except Exception:
			rendered_body = full_preview

	# Clean up any leftover unparsed Jinja markers in preview subject if any
	rendered_subject = re.sub(r"\{\{[^}]+\}\}", "", rendered_subject).strip()

	return {
		"name": template.name,
		"subject": rendered_subject,
		"content": rendered_body,
		"body_content": body_content,
		"raw_subject": template.subject or "",
		"raw_content": raw_body,
		"is_branded": is_branded,
		"sample_recipient": {
			"full_name": full_name,
			"first_name": first_name,
			"organization": org_name,
			"email": email_addr,
		},
	}


@frappe.whitelist()
@sales_user_only
def render_email_preview(
	content: str = "",
	subject: str = "",
	contact: str | None = None,
	template_name: str | None = None,
	is_branded: bool | int | str = False,
) -> dict[str, Any]:
	"""Render custom or edited email content and subject with contact or sample personalization."""
	import re

	contact_doc = (
		frappe.get_doc("Contact", contact) if (contact and frappe.db.exists("Contact", contact)) else None
	)

	if contact_doc:
		doc_dict = contact_doc.as_dict()
		first_name = doc_dict.get("first_name") or (doc_dict.get("full_name") or "").split(" ")[0] or ""
		last_name = doc_dict.get("last_name") or ""
		full_name = doc_dict.get("full_name") or f"{first_name} {last_name}".strip() or "there"
		org_name = doc_dict.get("company_name") or ""
		email_addr = doc_dict.get("email_id") or ""
		phone_no = doc_dict.get("mobile_no") or ""
	else:
		first_name = "Alex"
		last_name = "Morgan"
		full_name = "Alex Morgan"
		org_name = "Acme Corp"
		email_addr = "alex.morgan@example.com"
		phone_no = "+1 555-0199"
		doc_dict = {
			"first_name": first_name,
			"last_name": last_name,
			"full_name": full_name,
			"company_name": org_name,
			"organization": org_name,
			"email_id": email_addr,
			"mobile_no": phone_no,
		}

	doc_dict["first_name"] = first_name
	doc_dict["last_name"] = last_name
	doc_dict["full_name"] = full_name
	doc_dict["organization"] = org_name
	doc_dict["prospect_name"] = full_name
	doc_dict["company_name"] = org_name

	context = {
		"doc": doc_dict,
		"first_name": first_name,
		"last_name": last_name,
		"full_name": full_name,
		"organization": org_name,
		"company_name": org_name,
		"prospect_name": full_name,
		"email": email_addr,
		"mobile_no": phone_no,
	}

	try:
		rendered_subject = frappe.render_template(subject or "", context)
	except Exception:
		rendered_subject = subject or ""

	# Check if branded wrapping should be applied
	should_wrap = (
		bool(is_branded)
		or (template_name and is_branded_template(template_name))
		or (template_name == "Demo")
	)
	target_content = content or ""
	if should_wrap and not ("<!doctype html" in target_content.lower() or "<html" in target_content.lower()):
		target_content = wrap_in_branded_template(target_content, template_name or "Demo")

	sig_html = get_clean_user_signature(frappe.session.user)
	target_content = append_signature_to_email_content(target_content, sig_html)

	try:
		rendered_body = frappe.render_template(target_content, context)
	except Exception:
		rendered_body = target_content

	rendered_subject = re.sub(r"\{\{[^}]+\}\}", "", rendered_subject).strip()

	return {
		"subject": rendered_subject,
		"content": rendered_body,
		"sample_recipient": {
			"full_name": full_name,
			"first_name": first_name,
			"organization": org_name,
			"email": email_addr,
		},
	}


@frappe.whitelist()
@sales_user_only
def send_task_email(
	task_name: str | None = None,
	contact: str | None = None,
	recipient: str | None = None,
	subject: str | None = None,
	content: str | None = None,
	cc: str | None = None,
	bcc: str | None = None,
	attachments: Any = None,
	send_now: bool | int | str = False,
	template_name: str | None = None,
	is_branded: bool | int | str = False,
) -> dict[str, Any]:
	"""Send an email from My Task workspace for a specific allocated task."""
	current_user = frappe.session.user
	is_admin = is_admin_user(current_user)

	contact_name = contact
	task_doc = None

	if task_name and frappe.db.exists("CRM Daily Allocation", task_name):
		task_doc = frappe.get_doc("CRM Daily Allocation", task_name)
		if not is_admin and task_doc.assigned_to != current_user:
			frappe.throw(
				_("Permission denied. You can only send emails for your own tasks."), frappe.PermissionError
			)
		contact_name = task_doc.contact
	elif contact:
		# Locate active task for current user or admin
		t_filters = {"contact": contact}
		if not is_admin:
			t_filters["assigned_to"] = current_user
		t_name = frappe.db.get_value("CRM Daily Allocation", t_filters, "name")
		if t_name:
			task_doc = frappe.get_doc("CRM Daily Allocation", t_name)
			task_name = task_doc.name
	else:
		frappe.throw(_("Either task_name or contact must be provided."))

	if not recipient and contact_name and frappe.db.exists("Contact", contact_name):
		c_doc = frappe.get_doc("Contact", contact_name)
		recipient = c_doc.email_id or (c_doc.email_ids[0].email_id if c_doc.email_ids else "")

	if not recipient:
		frappe.throw(_("Recipient email is required."))
	if not subject or not content:
		frappe.throw(_("Subject and content are required."))

	user_email = frappe.db.get_value("User", current_user, "email") or current_user
	user_fullname = frappe.db.get_value("User", current_user, "full_name") or current_user

	comm = frappe.new_doc("Communication")
	comm.communication_type = "Communication"
	comm.communication_medium = "Email"
	comm.sent_or_received = "Sent"
	comm.sender = user_email
	comm.sender_full_name = user_fullname
	comm.recipients = recipient
	comm.cc = cc or ""
	comm.bcc = bcc or ""

	# Personalize subject & content if variables exist
	recip_doc = (
		frappe.get_doc("Contact", contact_name).as_dict()
		if contact_name and frappe.db.exists("Contact", contact_name)
		else {}
	)
	r_first_name = recip_doc.get("first_name") or (recip_doc.get("full_name") or "").split(" ")[0] or ""
	r_last_name = recip_doc.get("last_name") or ""
	r_full_name = recip_doc.get("full_name") or f"{r_first_name} {r_last_name}".strip() or "there"
	r_org_name = recip_doc.get("company_name") or recip_doc.get("organization") or ""

	recip_doc["first_name"] = r_first_name
	recip_doc["last_name"] = r_last_name
	recip_doc["full_name"] = r_full_name
	recip_doc["organization"] = r_org_name
	recip_doc["prospect_name"] = r_full_name
	recip_doc["company_name"] = r_org_name

	recip_ctx = {
		"doc": recip_doc,
		"first_name": r_first_name,
		"last_name": r_last_name,
		"full_name": r_full_name,
		"organization": r_org_name,
		"company_name": r_org_name,
		"prospect_name": r_full_name,
		"email": recipient,
		"mobile_no": recip_doc.get("mobile_no") or "",
	}
	final_subject = subject or ""
	final_content = content or ""
	should_wrap = (
		bool(is_branded)
		or (template_name and is_branded_template(template_name))
		or (template_name == "Demo")
	)
	if should_wrap and not ("<!doctype html" in final_content.lower() or "<html" in final_content.lower()):
		final_content = wrap_in_branded_template(final_content, template_name or "Demo")

	sig_html = get_clean_user_signature(current_user)
	final_content = append_signature_to_email_content(final_content, sig_html)

	try:
		final_subject = frappe.render_template(final_subject, recip_ctx)
	except Exception:
		pass
	try:
		final_content = frappe.render_template(final_content, recip_ctx)
	except Exception:
		pass

	comm.subject = final_subject
	comm.content = final_content
	comm.reference_doctype = "Contact"
	comm.reference_name = contact_name
	comm.delivery_status = "Sending"
	comm.flags.ignore_permissions = True
	comm.flags.skip_add_signature = True
	comm.insert()

	# Process attachments if supplied
	has_attachments = False
	if attachments:
		if isinstance(attachments, str):
			try:
				attachments = json.loads(attachments)
			except Exception:
				attachments = [a.strip() for a in attachments.split(",") if a.strip()]
		if isinstance(attachments, list):
			for att in attachments:
				file_url = (
					att.get("file_url")
					if isinstance(att, dict)
					else (att if isinstance(att, str) and "/" in att else None)
				)
				file_name_candidate = (
					att.get("name")
					if isinstance(att, dict)
					else (att if isinstance(att, str) and "/" not in att else None)
				)
				file_name = None
				if file_url:
					file_name = frappe.db.get_value("File", {"file_url": file_url}, "name")
				if not file_name and file_name_candidate and frappe.db.exists("File", file_name_candidate):
					file_name = file_name_candidate
				if file_name:
					frappe.db.set_value(
						"File",
						file_name,
						{
							"attached_to_doctype": "Communication",
							"attached_to_name": comm.name,
						},
					)
					has_attachments = True
	if has_attachments:
		comm.db_set("has_attachment", 1)

	# Verify outgoing Email Account resolution
	outgoing_account = comm.get_outgoing_email_account()
	if not outgoing_account:
		frappe.throw(
			_(
				"No outgoing Email Account found for {0}. Please configure an outgoing Email Account in Settings > Email Account."
			).format(user_email),
			frappe.OutgoingEmailError,
		)

	# Send email through Frappe supported email mechanism
	is_send_now = frappe.parse_json(send_now) if isinstance(send_now, str) else bool(send_now)
	try:
		comm.send_email(now=is_send_now)
		comm.set_delivery_status(commit=True)
	except Exception as e:
		comm.db_set("delivery_status", "Error")
		frappe.db.commit()
		frappe.throw(_("Failed to send email: {0}").format(str(e)))

	# Advance task from To Do to In Progress if currently To Do
	if task_name and frappe.db.get_value("CRM Daily Allocation", task_name, "status") == "To Do":
		frappe.db.set_value("CRM Daily Allocation", task_name, "status", "In Progress")
	elif contact_name:
		check_and_advance_task_to_in_progress(contact=contact_name, email=recipient)

	frappe.db.commit()

	# Fetch created Email Queue record if any
	queue_records = frappe.get_all(
		"Email Queue",
		filters={"communication": comm.name},
		fields=["name", "status", "error"],
		order_by="creation desc",
		limit=1,
	)
	queue_name = queue_records[0].name if queue_records else None
	queue_status = queue_records[0].status if queue_records else None

	comm.reload()
	current_delivery_status = comm.delivery_status or ("Sent" if queue_status == "Sent" else "Sending")

	return {
		"success": True,
		"communication": comm.name,
		"email_queue": queue_name,
		"queue_status": queue_status,
		"delivery_status": current_delivery_status,
		"task_status": "In Progress",
		"message": _("Email sent successfully")
		if current_delivery_status == "Sent"
		else _("Email queued successfully"),
	}


@frappe.whitelist()
@sales_user_only
def log_task_call(
	task_name: str,
	call_type: str = "Outgoing",
	phone: str | None = None,
	duration: int | str = 0,
	status: str = "Completed",
	note: str | None = None,
) -> dict[str, Any]:
	"""Log a phone call from My Task workspace for a specific allocated task."""
	if not frappe.db.exists("CRM Daily Allocation", task_name):
		frappe.throw(_("Task {0} not found.").format(task_name), frappe.DoesNotExistError)

	task = frappe.get_doc("CRM Daily Allocation", task_name)
	current_user = frappe.session.user
	if not is_admin_user(current_user) and task.assigned_to != current_user:
		frappe.throw(
			_("Permission denied. You can only log calls for your own tasks."), frappe.PermissionError
		)

	phone_val = phone or task.mobile_no or "0000000000"

	try:
		dur_val = int(duration)
	except (ValueError, TypeError):
		dur_val = 0

	call_doc = frappe.new_doc("CRM Call Log")
	call_doc.type = call_type
	call_doc.status = status
	call_doc.duration = dur_val
	call_doc.reference_doctype = "Contact"
	call_doc.reference_docname = task.contact

	user_phone = frappe.db.get_value("User", current_user, "phone") or "+10000000000"
	if call_type == "Outgoing":
		call_doc.caller = current_user
		call_doc.receiver = None
		call_doc.to = phone_val
		setattr(call_doc, "from", user_phone)
	else:
		call_doc.receiver = current_user
		call_doc.caller = None
		setattr(call_doc, "from", phone_val)
		call_doc.to = user_phone

	call_doc.flags.ignore_permissions = True
	call_doc.insert()

	if note:
		note_doc = frappe.new_doc("FCRM Note")
		note_doc.title = _("Call with {0}").format(task.contact_name or task.contact)
		note_doc.content = note
		note_doc.reference_doctype = "CRM Call Log"
		note_doc.reference_docname = call_doc.name
		note_doc.flags.ignore_permissions = True
		note_doc.insert()
		frappe.db.set_value("CRM Call Log", call_doc.name, "note", note_doc.name)

	# If status == 'Completed' and task is currently 'To Do', advance to 'In Progress'
	if status == "Completed" and frappe.db.get_value("CRM Daily Allocation", task_name, "status") == "To Do":
		frappe.db.set_value("CRM Daily Allocation", task_name, "status", "In Progress")

	frappe.db.commit()
	current_status = frappe.db.get_value("CRM Daily Allocation", task_name, "status")
	return {"success": True, "name": call_doc.name, "task_status": current_status}


@frappe.whitelist()
@sales_user_only
def bulk_update_tasks(
	tasks: Any,
	status: str | None = None,
	notes: str | None = None,
	follow_up_date: str | None = None,
) -> dict[str, Any]:
	"""Bulk update workflow status, notes, or follow-up date for selected tasks."""
	current_user = frappe.session.user
	is_admin = is_admin_user(current_user)

	if isinstance(tasks, str):
		try:
			tasks = json.loads(tasks)
		except Exception:
			tasks = [t.strip() for t in tasks.split(",") if t.strip()]

	allowed_statuses = set(VALID_STATUSES) | set(LEGACY_STATUSES)
	if status and status not in allowed_statuses:
		frappe.throw(_("Invalid status {0}. Allowed: {1}").format(status, ", ".join(VALID_STATUSES)))

	updated = 0
	for t_id in tasks:
		if frappe.db.exists("CRM Daily Allocation", t_id):
			doc = frappe.get_doc("CRM Daily Allocation", t_id)
			if not is_admin and doc.assigned_to != current_user:
				continue
			if status:
				doc.status = status
			if notes is not None:
				doc.notes = notes
			if follow_up_date is not None:
				doc.follow_up_date = follow_up_date or None
			doc.flags.ignore_permissions = True
			doc.save()
			updated += 1

	frappe.db.commit()
	return {"success": True, "updated": updated, "message": _("Updated {0} task(s).").format(updated)}


def _normalize_id_list(names: Any) -> list[str]:
	if not names:
		return []
	if isinstance(names, str):
		try:
			parsed = frappe.parse_json(names)
			if isinstance(parsed, (list, tuple)):
				names = parsed
			elif isinstance(parsed, str):
				names = [n.strip() for n in parsed.split(",") if n.strip()]
			else:
				names = [names]
		except Exception:
			names = [n.strip() for n in names.split(",") if n.strip()]
	elif isinstance(names, dict):
		names = [names]

	if not isinstance(names, (list, tuple)):
		return []

	clean: list[str] = []
	for item in names:
		val = item.get("name") or item.get("id") if isinstance(item, dict) else item
		if val is not None:
			s = str(val).strip()
			if s:
				clean.append(s)
	return list(dict.fromkeys(clean))


def _prefetch_bulk_email_recipients(doctype: str, batch_names: list[str]) -> dict[str, dict[str, Any]]:
	"""Pre-fetch recipient metadata for a batch to eliminate N+1 queries."""
	result: dict[str, dict[str, Any]] = {}
	if not batch_names:
		return result

	if doctype == "CRM Lead":
		leads = frappe.get_all(
			"CRM Lead",
			filters={"name": ["in", batch_names]},
			fields=["name", "email", "first_name", "last_name", "lead_name", "organization", "mobile_no"],
		)
		for row in leads:
			full = (
				row.get("lead_name") or f"{row.get('first_name') or ''} {row.get('last_name') or ''}".strip()
			)
			result[row["name"]] = {
				"email": (row.get("email") or "").strip(),
				"contact_name": None,
				"lead_name": row["name"],
				"doc": {
					**row,
					"full_name": full,
					"company_name": row.get("organization") or "",
				},
			}
	elif doctype == "Contact":
		contacts = frappe.get_all(
			"Contact",
			filters={"name": ["in", batch_names]},
			fields=["name", "email_id", "first_name", "last_name", "full_name", "company_name", "mobile_no"],
		)
		child_emails = frappe.get_all(
			"Contact Email",
			filters={"parent": ["in", batch_names], "parenttype": "Contact"},
			fields=["parent", "email_id", "is_primary"],
			order_by="is_primary desc, idx asc",
		)
		fallback_email_map: dict[str, str] = {}
		for ce in child_emails:
			if ce.get("email_id") and ce["parent"] not in fallback_email_map:
				fallback_email_map[ce["parent"]] = ce["email_id"].strip()

		lead_rows = (
			frappe.get_all(
				"CRM Lead",
				filters={"contact": ["in", batch_names]},
				fields=["name", "contact"],
			)
			if frappe.get_meta("CRM Lead").has_field("contact")
			else []
		)
		lead_map = {lr["contact"]: lr["name"] for lr in lead_rows if lr.get("contact")}

		for row in contacts:
			email = (row.get("email_id") or fallback_email_map.get(row["name"]) or "").strip()
			result[row["name"]] = {
				"email": email,
				"contact_name": row["name"],
				"lead_name": lead_map.get(row["name"]),
				"doc": dict(row),
			}
	elif doctype == "CRM Daily Allocation":
		allocs = frappe.get_all(
			"CRM Daily Allocation",
			filters={"name": ["in", batch_names]},
			fields=["name", "contact", "email"],
		)
		contact_ids = [a["contact"] for a in allocs if a.get("contact")]
		contact_map = _prefetch_bulk_email_recipients("Contact", contact_ids) if contact_ids else {}
		for a in allocs:
			c_info = contact_map.get(a.get("contact") or "", {})
			result[a["name"]] = {
				"email": (a.get("email") or c_info.get("email") or "").strip(),
				"contact_name": a.get("contact"),
				"lead_name": c_info.get("lead_name"),
				"doc": c_info.get("doc") or {},
			}
	return result


def _execute_bulk_email_job(
	doctype: str,
	names: list[str],
	subject: str,
	base_content: str,
	user: str,
	user_email: str,
	user_fullname: str,
	batch_size: int = 25,
	job_token: str | None = None,
) -> dict[str, Any]:
	"""Execute bulk email creation & queuing in controlled batches with deduplication and error isolation."""
	from frappe.utils import validate_email_address

	batch_size = min(max(int(batch_size or 25), 1), 100)
	total = len(names)
	sent_count = 0
	skipped_count = 0
	failed_count = 0
	errors: list[str] = []
	seen_emails: set[str] = set()

	def _update_progress(done: bool = False):
		if not job_token:
			return
		payload = {
			"job_token": job_token,
			"owner": user,
			"total": total,
			"sent": sent_count,
			"skipped": skipped_count,
			"failed": failed_count,
			"processed": sent_count + skipped_count + failed_count,
			"done": done,
			"errors": errors[:20],
		}
		frappe.cache.set_value(f"crm_bulk_email_status:{job_token}", payload, expires_in_sec=3600)
		try:
			event = "crm_bulk_email_complete" if done else "crm_bulk_email_progress"
			frappe.publish_realtime(event, payload, user=user)
		except Exception:
			pass

	_update_progress(done=False)

	for start in range(0, total, batch_size):
		batch = names[start : start + batch_size]
		prefetched = _prefetch_bulk_email_recipients(doctype, batch)

		for item in batch:
			info = prefetched.get(item)
			if not info:
				skipped_count += 1
				errors.append(f"{item}: Record not found")
				continue

			recip_email = (info.get("email") or "").strip()
			if not recip_email or not validate_email_address(recip_email, throw=False):
				skipped_count += 1
				errors.append(f"{item}: Invalid or missing email address")
				continue

			email_key = recip_email.lower()
			if email_key in seen_emails:
				skipped_count += 1
				continue
			seen_emails.add(email_key)

			contact_name = info.get("contact_name")
			lead_name = info.get("lead_name")
			recip_dict = dict(info.get("doc") or {})

			r_first_name = (
				recip_dict.get("first_name") or (recip_dict.get("full_name") or "").split(" ")[0] or ""
			)
			r_last_name = recip_dict.get("last_name") or ""
			r_full_name = recip_dict.get("full_name") or f"{r_first_name} {r_last_name}".strip() or "there"
			r_org_name = recip_dict.get("company_name") or recip_dict.get("organization") or ""

			recip_dict["first_name"] = r_first_name
			recip_dict["recipient_first_name"] = r_first_name or "there"
			recip_dict["last_name"] = r_last_name
			recip_dict["full_name"] = r_full_name
			recip_dict["organization"] = r_org_name
			recip_dict["prospect_name"] = r_full_name
			recip_dict["company_name"] = r_org_name

			recip_context = {
				"doc": recip_dict,
				"first_name": r_first_name,
				"recipient_first_name": r_first_name or "there",
				"last_name": r_last_name,
				"full_name": r_full_name,
				"organization": r_org_name,
				"company_name": r_org_name,
				"prospect_name": r_full_name,
				"email": recip_email,
				"mobile_no": recip_dict.get("mobile_no") or "",
				"sender_name": user_fullname,
				"sender_full_name": user_fullname,
			}

			try:
				personalized_subject = frappe.render_template(subject, recip_context)
				personalized_content = frappe.render_template(base_content, recip_context)
			except Exception as render_err:
				failed_count += 1
				err_msg = f"{item}: Template rendering failed - {render_err}"
				errors.append(err_msg)
				frappe.log_error(title=f"Bulk Email Template Error ({item})", message=frappe.get_traceback())
				continue

			sp_name = f"bulk_email_{frappe.generate_hash(length=6)}"
			try:
				frappe.db.savepoint(sp_name)
				comm = frappe.new_doc("Communication")
				comm.communication_type = "Communication"
				comm.communication_medium = "Email"
				comm.sent_or_received = "Sent"
				comm.sender = user_email
				comm.sender_full_name = user_fullname
				comm.recipients = recip_email
				comm.subject = personalized_subject
				comm.content = personalized_content
				comm.reference_doctype = (
					"Contact" if contact_name else ("CRM Lead" if lead_name else "Contact")
				)
				comm.reference_name = contact_name or lead_name or item
				comm.delivery_status = "Sending"
				comm.flags.ignore_permissions = True
				comm.flags.skip_add_signature = True
				comm.insert()

				comm.send_email(now=False)
				comm.set_delivery_status(commit=False)

				check_and_advance_task_to_in_progress(
					contact=contact_name,
					lead=lead_name,
					email=recip_email,
				)
				sent_count += 1
			except Exception as e:
				frappe.db.rollback(save_point=sp_name)
				failed_count += 1
				errors.append(f"{item}: {e}")
				frappe.log_error(title=f"Bulk Email Send Error ({item})", message=frappe.get_traceback())

		frappe.db.commit()
		_update_progress(done=False)

	_update_progress(done=True)
	return {
		"success": True,
		"sent": sent_count,
		"skipped": skipped_count,
		"failed": failed_count,
		"total": total,
		"errors": errors,
	}


def _get_authorized_job_status(cache_key: str) -> dict[str, Any]:
	data = frappe.cache.get_value(cache_key)
	if not data or not isinstance(data, dict):
		frappe.throw(_("Background job not found or expired."), frappe.DoesNotExistError)

	owner = data.get("owner")
	current_user = frappe.session.user
	is_admin = current_user == "Administrator" or "System Manager" in frappe.get_roles(current_user)
	if owner != current_user and not is_admin:
		frappe.throw(_("Not permitted to access this background job status."), frappe.PermissionError)

	return {k: v for k, v in data.items() if k != "owner"}


@frappe.whitelist()
@sales_user_only
def get_bulk_email_status(job_token: str) -> dict[str, Any]:
	"""Poll status of a background bulk email job (owner or System Manager/Administrator only)."""
	if not job_token or not str(job_token).strip():
		frappe.throw(_("Missing job token."), frappe.ValidationError)
	return _get_authorized_job_status(f"crm_bulk_email_status:{str(job_token).strip()}")


@frappe.whitelist()
@sales_user_only
def send_bulk_email(
	doctype: str,
	names: Any,
	subject: str,
	content: str,
	template_name: str | None = None,
	is_branded: bool | int | str = False,
	batch_size: int = 25,
	run_sync: bool | int | str = False,
) -> dict[str, Any]:
	"""Send bulk email to selected Contacts, Leads, or Tasks using batch background processing."""
	clean_names = _normalize_id_list(names)

	if not clean_names:
		frappe.throw(_("Please select at least one recipient."))

	if not subject or not content:
		frappe.throw(_("Email subject and content cannot be empty."))

	current_user = frappe.session.user
	user_email = frappe.db.get_value("User", current_user, "email") or current_user
	user_fullname = frappe.db.get_value("User", current_user, "full_name") or current_user

	from frappe.email.doctype.email_account.email_account import EmailAccount

	outgoing_acc = EmailAccount.find_outgoing(match_by_email=user_email, match_by_doctype="Contact")
	if not outgoing_acc:
		frappe.throw(
			_(
				"No outgoing Email Account found for {0}. Please configure an outgoing Email Account in Settings > Email Account."
			).format(user_email),
			frappe.OutgoingEmailError,
		)

	base_content = content or ""
	should_wrap = (
		bool(is_branded)
		or (template_name and is_branded_template(template_name))
		or (template_name == "Demo")
	)
	if should_wrap and not ("<!doctype html" in base_content.lower() or "<html" in base_content.lower()):
		base_content = wrap_in_branded_template(base_content, template_name or "Demo")

	sig_html = get_clean_user_signature(current_user)
	base_content = append_signature_to_email_content(base_content, sig_html)

	batch_size = min(max(int(batch_size or 25), 1), 100)
	force_sync = str(run_sync).lower() in ("1", "true", "yes") or run_sync is True

	if not force_sync and len(clean_names) > 20:
		job_token = frappe.generate_hash(length=12)
		frappe.cache.set_value(
			f"crm_bulk_email_status:{job_token}",
			{
				"job_token": job_token,
				"owner": current_user,
				"total": len(clean_names),
				"sent": 0,
				"skipped": 0,
				"failed": 0,
				"processed": 0,
				"done": False,
				"errors": [],
			},
			expires_in_sec=3600,
		)
		frappe.enqueue(
			"crm.api.daily_allocation._execute_bulk_email_job",
			queue="long",
			timeout=1800,
			doctype=doctype,
			names=clean_names,
			subject=subject,
			base_content=base_content,
			user=current_user,
			user_email=user_email,
			user_fullname=user_fullname,
			batch_size=batch_size,
			job_token=job_token,
		)
		return {
			"success": True,
			"queued": True,
			"job_token": job_token,
			"total": len(clean_names),
			"sent": 0,
			"skipped": 0,
			"failed": 0,
			"errors": [],
			"message": _("Queued bulk email job for {0} recipient(s) in background.").format(
				len(clean_names)
			),
		}

	res = _execute_bulk_email_job(
		doctype=doctype,
		names=clean_names,
		subject=subject,
		base_content=base_content,
		user=current_user,
		user_email=user_email,
		user_fullname=user_fullname,
		batch_size=batch_size,
	)
	res["queued"] = False
	res["message"] = (
		_("Queued bulk email for {0} recipient(s).").format(res["sent"])
		if res["sent"]
		else _("No emails were queued.")
	)
	return res


def _is_safe_pre_delivery_smtp_error(err: Exception) -> bool:
	"""
	Return True ONLY for clear pre-delivery connection/421 errors.
	Ambiguous timeout errors ('timed out', 'timeout', TimeoutError) return False
	because the SMTP server may have already accepted the email.
	"""
	err_lower = str(err).lower()
	if isinstance(err, TimeoutError) or "timed out" in err_lower or "timeout" in err_lower:
		return False
	if isinstance(
		err, (ConnectionRefusedError, ConnectionResetError, ConnectionAbortedError, BrokenPipeError)
	):
		return True
	return any(
		tok in err_lower
		for tok in (
			"connection refused",
			"connection reset",
			"421",
			"service not available",
			"try again later",
		)
	)


def _is_timeout_error(err: Exception) -> bool:
	err_lower = str(err).lower()
	return isinstance(err, TimeoutError) or "timed out" in err_lower or "timeout" in err_lower


def _execute_bulk_email_queue_job(
	eligible_names: list[str],
	force_send: bool = False,
	batch_size: int = 20,
	user: str | None = None,
	job_token: str | None = None,
	total_selected: int | None = None,
	initial_skipped: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
	"""Background worker that processes Email Queue records in controlled batches without duplicate sends."""
	import time

	from frappe.email.doctype.email_queue.email_queue import EmailQueue

	batch_size = min(max(int(batch_size or 20), 1), 50)
	sent_list: list[str] = []
	failed_list: list[dict[str, str]] = []
	skipped_list: list[dict[str, str]] = list(initial_skipped or [])
	total_count = total_selected if total_selected is not None else len(eligible_names)
	eligible_statuses = (
		("Not Sent", "Partially Sent", "Error") if force_send else ("Not Sent", "Partially Sent")
	)

	def _publish_status(done: bool = False):
		if not job_token:
			return
		payload = {
			"job_token": job_token,
			"owner": user,
			"total_selected": total_count,
			"eligible": len(eligible_names),
			"sent": len(sent_list),
			"failed": len(failed_list),
			"skipped": len(skipped_list),
			"processed": len(sent_list) + len(failed_list),
			"done": done,
			"details": {
				"sent": sent_list,
				"failed": failed_list[:20],
				"skipped": skipped_list[:20],
			},
		}
		frappe.cache.set_value(f"crm_email_queue_bulk_status:{job_token}", payload, expires_in_sec=3600)
		if user:
			try:
				event = "crm_email_queue_bulk_complete" if done else "crm_email_queue_bulk_progress"
				frappe.publish_realtime(event, payload, user=user)
			except Exception:
				pass

	_publish_status(done=False)

	for start in range(0, len(eligible_names), batch_size):
		batch = eligible_names[start : start + batch_size]
		for q_name in batch:
			sp_name = f"eq_send_{frappe.generate_hash(length=6)}"
			try:
				cur_status = frappe.db.get_value("Email Queue", q_name, "status")
				if cur_status not in eligible_statuses:
					skipped_list.append({"name": q_name, "reason": f"Skipped (current status: {cur_status})"})
					continue

				# If retrying an Error record with force_send=True, move Error -> Not Sent atomically
				# so native EmailQueue.claim() can claim it ('Not Sent' / 'Partially Sent' -> 'Sending').
				if cur_status == "Error" and force_send:
					frappe.db.sql(
						"UPDATE `tabEmail Queue` SET status = 'Not Sent' WHERE name = %s AND status = 'Error'",
						(q_name,),
					)
					frappe.db.commit()

				queue_doc = EmailQueue.find(q_name)
				if not queue_doc:
					skipped_list.append({"name": q_name, "reason": "Document not found"})
					continue

				frappe.db.savepoint(sp_name)
				# Bounded retry ONLY for safe pre-delivery connection / 421 errors (never on timeouts)
				for attempt in range(2):
					try:
						queue_doc.send(force_send=True)
						break
					except Exception as send_err:
						if attempt == 0 and _is_safe_pre_delivery_smtp_error(send_err):
							# Reload from DB and verify latest persisted status before retrying
							persisted_status = frappe.db.get_value("Email Queue", q_name, "status")
							if persisted_status in ("Sent", "Error"):
								break
							reloaded_doc = EmailQueue.find(q_name)
							if not reloaded_doc:
								break
							queue_doc = reloaded_doc
							time.sleep(1)
							continue
						raise

				frappe.db.commit()
				final_status = frappe.db.get_value("Email Queue", q_name, "status")

				# NEVER mark as Sent unless Email Queue confirms status == 'Sent'
				if final_status == "Sent":
					sent_list.append(q_name)
				elif final_status == "Error":
					failed_list.append({"name": q_name, "error": "SMTP send failed, marked as Error"})
				elif final_status == "Sending":
					# Interrupted while Sending without exception: mark Error for manual review to avoid duplicate sends
					frappe.db.set_value(
						"Email Queue",
						q_name,
						{
							"status": "Error",
							"error": "Email Queue remained in Sending state after send(); marked Error for manual review to prevent duplicate delivery.",
						},
						update_modified=False,
					)
					frappe.db.commit()
					failed_list.append(
						{
							"name": q_name,
							"error": "Incomplete delivery (status remained Sending; marked Error)",
						}
					)
				else:
					failed_list.append(
						{"name": q_name, "error": f"Incomplete delivery (status: {final_status})"}
					)

				if not frappe.flags.in_test:
					time.sleep(0.2)
			except Exception as e:
				try:
					frappe.db.rollback(save_point=sp_name)
				except Exception:
					frappe.db.rollback()
				persisted_after_err = frappe.db.get_value("Email Queue", q_name, "status")
				if persisted_after_err == "Sent":
					# Delivery already succeeded and committed before exception
					sent_list.append(q_name)
					continue

				if _is_timeout_error(e):
					err_note = (
						"Uncertain SMTP delivery outcome (timeout); marked Error for manual review "
						"to prevent automatic resend by custom jobs or Frappe's native Email Queue scheduler.\n"
						f"{frappe.get_traceback()}"
					)
					frappe.log_error(
						title=f"Uncertain SMTP Delivery (Timeout) {q_name}",
						message=err_note,
					)
					frappe.db.set_value(
						"Email Queue",
						q_name,
						{"status": "Error", "error": err_note},
						update_modified=False,
					)
					frappe.db.commit()
					failed_list.append(
						{
							"name": q_name,
							"error": "Uncertain SMTP delivery outcome (timeout); marked Error for manual review to prevent duplicate delivery.",
						}
					)
				else:
					frappe.log_error(
						title=f"Bulk Send Email Queue Error {q_name}", message=frappe.get_traceback()
					)
					frappe.db.set_value("Email Queue", q_name, "status", "Error", update_modified=False)
					frappe.db.commit()
					failed_list.append({"name": q_name, "error": str(e)})

		_publish_status(done=False)

	_publish_status(done=True)
	return {
		"total_selected": total_count,
		"eligible": len(eligible_names),
		"sent": len(sent_list),
		"failed": len(failed_list),
		"skipped": len(skipped_list),
		"details": {
			"sent": sent_list,
			"failed": failed_list,
			"skipped": skipped_list,
		},
	}


@frappe.whitelist()
@sales_user_only
def get_bulk_email_queue_status(job_token: str) -> dict[str, Any]:
	"""Poll status of a background Email Queue bulk send job (owner or System Manager/Administrator only)."""
	if not job_token or not str(job_token).strip():
		frappe.throw(_("Missing job token."), frappe.ValidationError)
	return _get_authorized_job_status(f"crm_email_queue_bulk_status:{str(job_token).strip()}")


@frappe.whitelist()
@sales_user_only
def bulk_send_email_queue(
	names: list[str] | str,
	force_send: bool = False,
	batch_size: int = 20,
	run_sync: bool | int | str = False,
) -> dict[str, Any]:
	"""Bulk send selected Email Queue records in controlled background batches."""
	clean_names = _normalize_id_list(names)
	if not clean_names:
		frappe.throw(_("No valid Email Queue record names found in selection."))

	user = frappe.session.user
	if user != "Administrator" and not frappe.has_permission("Email Queue", "write"):
		user_roles = set(frappe.get_roles(user))
		if not user_roles.intersection({"System Manager", "Sales Manager", "CRM Manager"}):
			frappe.throw(_("Permission denied to send Email Queue."), frappe.PermissionError)

	force_flag = str(force_send).lower() in ("1", "true", "yes") or force_send is True
	records = frappe.get_all(
		"Email Queue",
		filters={"name": ["in", clean_names]},
		fields=["name", "status"],
	)

	eligible_names: list[str] = []
	skipped_list: list[dict[str, str]] = []
	found_names = {r["name"] for r in records}

	for missing in clean_names:
		if missing not in found_names:
			skipped_list.append({"name": missing, "reason": "Document not found"})

	for r in records:
		q_name = r["name"]
		st = r["status"]
		if st == "Sent":
			skipped_list.append({"name": q_name, "reason": "Already sent"})
		elif st == "Sending":
			skipped_list.append({"name": q_name, "reason": "Already being processed"})
		elif st == "Error" and not force_flag:
			skipped_list.append({"name": q_name, "reason": "Previous Error (retry not forced)"})
		elif st not in ("Not Sent", "Partially Sent", "Error"):
			skipped_list.append({"name": q_name, "reason": f"Status '{st}' not eligible for sending"})
		else:
			eligible_names.append(q_name)

	if not eligible_names:
		return {
			"queued": False,
			"total_selected": len(clean_names),
			"eligible": 0,
			"sent": 0,
			"failed": 0,
			"skipped": len(skipped_list),
			"details": {"sent": [], "failed": [], "skipped": skipped_list},
		}

	force_sync = str(run_sync).lower() in ("1", "true", "yes") or run_sync is True
	if not force_sync:
		job_token = frappe.generate_hash(length=12)
		frappe.cache.set_value(
			f"crm_email_queue_bulk_status:{job_token}",
			{
				"job_token": job_token,
				"owner": user,
				"total_selected": len(clean_names),
				"eligible": len(eligible_names),
				"sent": 0,
				"failed": 0,
				"skipped": len(skipped_list),
				"processed": 0,
				"done": False,
				"details": {"sent": [], "failed": [], "skipped": skipped_list[:20]},
			},
			expires_in_sec=3600,
		)
		frappe.enqueue(
			"crm.api.daily_allocation._execute_bulk_email_queue_job",
			queue="long",
			timeout=1800,
			eligible_names=eligible_names,
			force_send=force_flag,
			batch_size=min(max(int(batch_size or 20), 1), 50),
			user=user,
			job_token=job_token,
			total_selected=len(clean_names),
			initial_skipped=skipped_list,
		)
		return {
			"queued": True,
			"job_token": job_token,
			"total_selected": len(clean_names),
			"eligible": len(eligible_names),
			"sent": 0,
			"failed": 0,
			"skipped": len(skipped_list),
			"details": {"sent": [], "failed": [], "skipped": skipped_list},
		}

	res = _execute_bulk_email_queue_job(
		eligible_names=eligible_names,
		force_send=force_flag,
		batch_size=min(max(int(batch_size or 20), 1), 50),
		user=user,
		total_selected=len(clean_names),
		initial_skipped=skipped_list,
	)
	res["queued"] = False
	return res
