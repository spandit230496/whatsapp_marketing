// Copyright (c) 2026, Sandip Pandit and contributors
// For license information, please see license.txt

frappe.ui.form.on("WhatsApp Configuration", {
	refresh(frm) {
		// Add a "Test WhatsApp Message" button that opens a dialog to send one
		// free-form test message synchronously and show the real Cloud API
		// response (so credential/token errors are immediately visible).
		frm.add_custom_button(
			__("Test WhatsApp Message"),
			function () {
				open_whatsapp_test_dialog(frm);
			},
			__("Actions")
		);
	},
});

function open_whatsapp_test_dialog(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Test WhatsApp Message"),
		width: 480,
		fields: [
			{
				label: __("Recipient Phone Number"),
				fieldname: "recipient",
				fieldtype: "Data",
				reqd: 1,
				description: __("International format. Bare 10-digit numbers default to +91 (India)."),
				placeholder: __("e.g. 919937386803"),
			},
			{
				label: __("Test Message"),
				fieldname: "message",
				fieldtype: "Text",
				reqd: 1,
				placeholder: __("Hello! This is a test message from WhatsApp."),
			},
			{
				label: __("Result"),
				fieldname: "result",
				fieldtype: "HTML",
			},
		],
		primary_action_label: __("Send Test Message"),
		primary_action: function () {
			const recipient = d.get_value("recipient");
			const message = d.get_value("message");
			if (!recipient || !message) {
				frappe.msgprint(__("Enter a recipient phone number and test message."));
				return;
			}
			set_primary_label(d, __("Sending..."));
			d.disable_primary_action();
			frappe.call({
				method: "whatsapp_marketing.api.whatsapp_test.send_test_message",
				args: {
					config: frm.doc.name,
					recipient: recipient,
					message: message,
				},
				freeze: true,
				freeze_message: __("Sending test message..."),
				callback: function (r) {
					set_primary_label(d, __("Send Test Message"));
					d.enable_primary_action();
					if (r.message) {
						d.fields_dict.result.$wrapper.html(
							render_test_result(r.message)
						);
						if (r.message.success) {
							frappe.show_alert({
								message: r.message.message,
								indicator: "green",
							});
						} else {
							frappe.show_alert({
								message: r.message.message,
								indicator: "red",
							});
						}
					} else {
						d.fields_dict.result.$wrapper.html(
							render_test_result({
								success: false,
								message: "Unexpected response from server.",
							})
						);
					}
				},
				error: function (err) {
					set_primary_label(d, __("Send Test Message"));
					d.enable_primary_action();
					d.fields_dict.result.$wrapper.html(
						render_test_result({
							success: false,
							message: err.message || "Server error. Check the console.",
						})
					);
				},
			});
		},
	});
	d.show();
}

function render_test_result(result) {
	const ok = result.success;
	const badge = ok
		? '<span class="badge badge-pill" style="background:#d1fae5;color:#065f46;">Success</span>'
		: '<span class="badge badge-pill" style="background:#fee2e2;color:#991b1b;">Failed</span>';
	const resp = result.api_response
		? `<pre style="max-height:200px;overflow:auto;background:#f9fafb;border:1px solid #e5e7eb;border-radius:6px;padding:8px;font-size:12px;">${frappe.utils.escape_html(JSON.stringify(result.api_response, null, 2))}</pre>`
		: "";
	return `<div style="margin-top:8px;">
		<div>${badge} <strong>${frappe.utils.escape_html(result.message || "")}</strong></div>
		${resp}
	</div>`;
}

// Frappe 16.x removed Dialog.set_primary_action_label(). Use set_btn_label()
// on the dialog's primary button instead (the correct API in 16.68).
function set_primary_label(dialog, label) {
	try {
		if (typeof dialog.set_btn_label === "function") {
			dialog.set_btn_label(dialog.get_primary_btn(), label);
		} else if (typeof dialog.set_primary_action_label === "function") {
			dialog.set_primary_action_label(label);
		}
	} catch (e) {
		// Never let a label update break the send flow.
	}
}
