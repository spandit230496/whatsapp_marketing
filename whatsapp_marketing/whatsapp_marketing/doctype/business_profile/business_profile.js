// Copyright (c) 2026, Sandip Pandit
// License: MIT (see license.txt)

frappe.ui.form.on("Business Profile", {
	refresh: function (frm) {
		if (!frm.doc.name) return;

		// Generate / regenerate the customer-registration QR code.
		frm.add_custom_button(
			__("Generate QR Code"),
			function () {
				frappe.call({
					method: "whatsapp_marketing.api.registration.generate_qr",
					args: { business: frm.doc.name },
					freeze: true,
					freeze_message: __("Generating QR code..."),
					callback: function (r) {
						if (r.message) {
							frappe.msgprint({
								title: __("QR Code Generated"),
								indicator: "green",
								message: __("Registration URL: {0}", [r.message.url]),
							});
							frm.reload_doc();
						}
					},
				});
			},
			__("Customer Registration")
		);

		// Copy the registration URL to the clipboard.
		if (frm.doc.registration_url) {
			frm.add_custom_button(
				__("Copy Registration URL"),
				function () {
					frappe.utils.copy_to_clipboard(frm.doc.registration_url);
					frappe.msgprint(__("Registration URL copied to clipboard."));
				},
				__("Customer Registration")
			);
		}

		frm.add_custom_button(
			__("Dashboard"),
			function () {
				frappe.call({
					method: "whatsapp_marketing.api.health.dashboard",
					args: { business: frm.doc.name },
					callback: function (r) {
						if (r.message) {
							let msg = __("Customers: {0} | Campaigns: {1} | Messages: {2} | Failed: {3} | Coupons: {4}",
								[r.message.totals.customers || 0, r.message.totals.campaigns || 0,
								 r.message.totals.messages || 0, r.message.totals.failed || 0,
								 r.message.totals.coupons || 0]);
							frappe.msgprint({ title: __("Business Dashboard"), indicator: "blue", message: msg });
						}
					},
				});
			},
			__("Reports")
		);
	},
});
