// Copyright (c) 2026, Sandip Pandit
// License: MIT (see license.txt)

// Customer Registration webform — prefill the business from the QR URL (?business=<name>)
// and make it read-only. The business is encoded in the QR code the customer scanned.
//
// NOTE: this file is loaded as an INLINE script (via `add_custom_context_and_script`),
// so `frappe.web_form` may not exist yet when it runs. Poll until the form instance
// + doc are ready before setting the value.

frappe.ready(function () {
	// Parse ?business=<name> from the current URL.
	let params = new URLSearchParams(window.location.search);
	let business = params.get("business");

	if (!business) {
		// No business in URL — show a helpful notice.
		$(".web-form").prepend(
			`<div class="alert alert-warning" role="alert">
				No business selected. Please scan a business QR code to register.
			</div>`
		);
		return;
	}

	// Poll until frappe.web_form and its doc are ready, then set the business value.
	let attempts = 0;
	let timer = setInterval(function () {
		attempts++;
		if (frappe.web_form && frappe.web_form.doc) {
			clearInterval(timer);
			// The `business` field is read_only + was hidden, so Frappe's webform
			// does NOT bind it to `doc` (only submittable fields are bound). Set it
			// directly on `doc` so it serializes into the submit payload.
			frappe.web_form.doc.business = business;
			frappe.web_form.set_value("business", business);
			frappe.web_form.set_df_property("business", "read_only", 1);
			// Keep the business field HIDDEN (webform JSON sets hidden:1). The
			// customer does not need to see/edit it — it's encoded in the QR.
			frappe.web_form.set_df_property("business", "label", "Business");
			frappe.web_form.set_df_property(
				"business",
				"description",
				"This registration is for the business you scanned."
			);
		} else if (attempts > 50) {
			// Give up after ~10s.
			clearInterval(timer);
		}
	}, 200);

	// Fetch + display the business name in a banner.
	frappe.call({
		method: "whatsapp_marketing.api.registration.get_business",
		args: { business: business },
		callback: function (r) {
			if (r.message) {
				$(".web-form").prepend(
					`<div class="alert alert-info" role="alert">
						<b>${frappe.utils.escape_html(r.message.business_name)}</b> —
						Welcome! Please fill your details to join this business.
					</div>`
				);
			}
		},
	});
});
