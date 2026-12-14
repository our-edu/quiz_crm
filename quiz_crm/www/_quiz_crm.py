import frappe
from frappe import _
from frappe.utils.telemetry import capture

from quiz_crm.quiz_crm.utils import get_quiz_path, get_quiz_route

no_cache = 1


def get_context():
	context = frappe._dict()
	context.boot = get_boot()
	frappe.db.commit()

	app_path = frappe.form_dict.get("app_path")
	favicon = frappe.db.get_single_value("Website Settings", "favicon") or "/assets/quiz_crm/frontend/favicon.png"
	title = frappe.db.get_single_value("Website Settings", "app_name") or "Quiz CRM"

	context.meta = get_meta(app_path, title, favicon)
	context.title = title
	context.favicon = favicon

	capture("active_site", "quiz_crm")
	return context


def get_boot():
	return frappe._dict(
		{
			"frappe_version": frappe.__version__,
			"read_only_mode": frappe.flags.read_only,
			"csrf_token": frappe.sessions.get_csrf_token(),
			"site_name": frappe.local.site,
			"quiz_path": get_quiz_path(),
		}
	)


def get_meta(app_path, title, favicon):
	meta = frappe._dict(get_meta_from_document(app_path) if app_path else {})
	meta.setdefault("title", title)
	meta.setdefault("image", favicon)
	meta.setdefault("description", "")
	meta.setdefault("keywords", "")
	return meta


def get_meta_from_document(app_path):
	if app_path == "quizzes":
		return {
			"title": _("Quizzes"),
			"link": get_quiz_route("quizzes"),
		}

	parts = app_path.split("/")
	if len(parts) == 2 and parts[0] == "quizzes":
		title = frappe.db.get_value("Quiz", parts[1], "title")
		if title:
			return {"title": title, "link": get_quiz_route(app_path)}

	return {}
