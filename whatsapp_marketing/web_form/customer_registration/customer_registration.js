// Copyright (c) 2026, Sandip Pandit
// License: MIT (see license.txt)

// Customer Registration webform — prefill the business from the QR URL (?business=<name>)
// and make it read-only. The business is encoded in the QR code the customer scanned.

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

	// Prefill the hidden business field once the webform is ready.
	frappe.web_form.on("load", function () {
		if (frappe.web_form.doc) {
			frappe.web_form.set_value("business", business);
			frappe.web_form.set_df_property("business", "read_only", 1);
			frappe.web_form.set_df_property("business", "hidden", 0);
			frappe.web_form.set_df_property("business", "label", "Business");
			frappe.web_form.set_df_property("business", "description", "This registration is for the business you scanned.");
		}
	});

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
