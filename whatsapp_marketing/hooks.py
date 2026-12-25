app_name = "whatsapp_marketing"
app_title = "WhatsApp Marketing"
app_publisher = "Sandip Pandit"
app_description = "WhatsApp Marketing & Customer Engagement Automation System"
app_email = "sandip@example.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "whatsapp_marketing",
# 		"logo": "/assets/whatsapp_marketing/logo.png",
# 		"title": "WhatsApp Marketing",
# 		"route": "/whatsapp_marketing",
# 		"has_permission": "whatsapp_marketing.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `whatsapp_marketing/dock/whatsapp_marketing/whatsapp_marketing.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/whatsapp_marketing/css/whatsapp_marketing.css"
# app_include_js = "/assets/whatsapp_marketing/js/whatsapp_marketing.js"

# include js, css files in header of web template
# web_include_css = "/assets/whatsapp_marketing/css/whatsapp_marketing.css"
# web_include_js = "/assets/whatsapp_marketing/js/whatsapp_marketing.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "whatsapp_marketing/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "whatsapp_marketing/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "whatsapp_marketing.utils.jinja_methods",
# 	"filters": "whatsapp_marketing.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "whatsapp_marketing.install.before_install"
# after_install = "whatsapp_marketing.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "whatsapp_marketing.uninstall.before_uninstall"
# after_uninstall = "whatsapp_marketing.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "whatsapp_marketing.utils.before_app_install"
# after_app_install = "whatsapp_marketing.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "whatsapp_marketing.utils.before_app_uninstall"
# after_app_uninstall = "whatsapp_marketing.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "whatsapp_marketing.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "whatsapp_marketing.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

notification_config = "whatsapp_marketing.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["whatsapp_marketing.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"Business Profile": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Customer Contact": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Customer Occasion": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Customer Communication Consent": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Customer Category": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Marketing Campaign": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Occasion Campaign": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Campaign Log": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Occasion Offer": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Marketing Coupon": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"WhatsApp Configuration": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"WhatsApp Template": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
	"Message Queue": "whatsapp_marketing.services.permissions.get_permission_query_conditions",
}

has_permission = {
	"Business Profile": "whatsapp_marketing.services.permissions.has_permission",
	"Customer Contact": "whatsapp_marketing.services.permissions.has_permission",
	"Customer Occasion": "whatsapp_marketing.services.permissions.has_permission",
	"Customer Communication Consent": "whatsapp_marketing.services.permissions.has_permission",
	"Customer Category": "whatsapp_marketing.services.permissions.has_permission",
	"Marketing Campaign": "whatsapp_marketing.services.permissions.has_permission",
	"Occasion Campaign": "whatsapp_marketing.services.permissions.has_permission",
	"Campaign Log": "whatsapp_marketing.services.permissions.has_permission",
	"Occasion Offer": "whatsapp_marketing.services.permissions.has_permission",
	"Marketing Coupon": "whatsapp_marketing.services.permissions.has_permission",
	"WhatsApp Configuration": "whatsapp_marketing.services.permissions.has_permission",
	"WhatsApp Template": "whatsapp_marketing.services.permissions.has_permission",
	"Message Queue": "whatsapp_marketing.services.permissions.has_permission",
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	"Sales Order": {
		"on_submit": "whatsapp_marketing.services.erpnext_integration.redeem_on_sales_order",
	},
	"Sales Invoice": {
		"on_submit": "whatsapp_marketing.services.erpnext_integration.redeem_on_sales_invoice",
	},
}

# Scheduled Tasks
# ---------------

scheduler_events = {
	"daily": [
		"whatsapp_marketing.tasks.process_daily_occasions",
	],
	"hourly": [
		"whatsapp_marketing.tasks.process_scheduled_campaigns",
		"whatsapp_marketing.tasks.maintain_message_queue",
	],
}

# Testing
# -------

# before_tests = "whatsapp_marketing.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "whatsapp_marketing.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
	"frappe.website.doctype.web_form.web_form.accept": "whatsapp_marketing.api.registration_override.customer_registration_accept",
}

# The customer-registration webform is STANDARD (is_standard=1), so Frappe
# auto-loads its module-path JS via `add_custom_context_and_script`:
#   whatsapp_marketing/whatsapp_marketing/web_form/customer_registration/customer_registration.js
# A `webform_include_js` hook pointing at the app-path copy would inject the
# SAME script a SECOND time (frappe.ready runs twice -> duplicate banner), so
# no webform_include_js is registered here.
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "whatsapp_marketing.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["whatsapp_marketing.utils.before_request"]
# after_request = ["whatsapp_marketing.utils.after_request"]

# Job Events
# ----------
# before_job = ["whatsapp_marketing.utils.before_job"]
# after_job = ["whatsapp_marketing.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"whatsapp_marketing.auth.validate"
# ]

# on_social_login = "whatsapp_marketing.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

