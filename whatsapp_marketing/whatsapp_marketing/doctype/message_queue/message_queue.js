// Message Queue form script — adds a "Retry" button for Failed/Cancelled messages.
frappe.ui.form.on("Message Queue", {
	refresh(frm) {
		const retryable = ["Failed", "Cancelled"].includes(frm.doc.status);
		if (retryable && !frm.is_new()) {
			frm.add_custom_button(
				__("Retry Message"),
				() => frm.trigger("retry_message"),
				__("Actions")
			);
		}
	},

	async retry_message(frm) {
		const confirmed = await frappe.confirm(
			__("Re-enqueue this message for sending? This resets the retry counter and sends it again.")
		);
		if (!confirmed) return;

		frappe.show_loading();
		try {
			const res = await frappe.call({
				method: "whatsapp_marketing.api.message_queue_actions.retry_message",
				args: { message_id: frm.doc.name },
				freeze: true,
				freeze_message: __("Re-enqueuing message..."),
			});
			frappe.hide_loading();
			if (res.message && res.message.status) {
				frappe.msgprint({
					title: __("Retry Started"),
					indicator: "blue",
					message: __("Message re-enqueued. New status: {0}").format(res.message.status),
				});
				frm.reload_doc();
			}
		} catch (e) {
			frappe.hide_loading();
			frappe.msgprint({
				title: __("Retry Failed"),
				indicator: "red",
				message: e.message || __("Could not retry the message."),
			});
		}
	},
});
