# Copyright (c) 2026, Smrikaam and contributors
# For license information, please see license.txt

from frappe.model.document import Document
from frappe.utils import get_url


class CRMJustCallSettings(Document):
	def validate(self):
		if not self.provider_name:
			self.provider_name = "JustCall"
		if not self.webhook_url:
			self.webhook_url = get_url("/api/method/crm.integrations.justcall.api.webhook")
