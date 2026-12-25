// Copyright (c) 2026, Sandip Pandit
// License: MIT (see license.txt)

frappe.ui.form.on("Marketing Campaign", {
	refresh: function (frm) {
		if (!frm.doc.name) return;
		if (frm.doc.sending_mode === "Manual") {
			frm.add_custom_button(
				__("Send WhatsApp Messages"),
				function () {
					// Step 1: preview the campaign (eligible count + sample message).
					frappe.call({
						method: "whatsapp_marketing.api.campaign.preview",
						args: { campaign: frm.doc.name },
						callback: function (r) {
							if (!r.message) return;
							let eligible = r.message.eligible_count || 0;
							if (eligible === 0) {
								frappe.msgprint(__("No eligible customers for this campaign."));
								return;
							}
							// Step 2: confirm dialog — this is the explicit confirmation.
							frappe.confirm(
								__("Send to {0} eligible customers?\n\n{1}",
									[eligible, r.message.preview || ""]),
								function () {
									frappe.call({
										method: "whatsapp_marketing.api.campaign.send",
										args: { campaign: frm.doc.name, confirm: true },
										freeze: true,
										freeze_message: __("Sending WhatsApp messages..."),
										callback: function (res) {
											frappe.msgprint(__("Campaign queued. Sending to {0} customers.",
												[res.message && res.message.queued]));
											frm.reload_doc();
										},
									});
								}
							);
						},
					});
				},
				__("Actions")
			);
		}
	},
});
