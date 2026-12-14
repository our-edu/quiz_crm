"""Shared helpers of the quiz (lead evaluation) app."""

import re

import frappe
from frappe import _

RE_SLUG_NOTALLOWED = re.compile("[^a-z0-9]+")

QUIZ_ROLES = ["Moderator", "Course Creator", "Batch Evaluator", "Quiz Student"]


def get_quiz_path():
	# The SPA runs under /lms unless the site sets "quiz_path".
	path = frappe.conf.get("quiz_path") or "lms"
	return path.strip("/")


def get_quiz_route(path=""):
	base = f"/{get_quiz_path()}"
	if not path:
		return base
	return f"{base}/{path.lstrip('/')}"


@frappe.whitelist()
def get_question_details(question: str) -> dict:
	if not has_quiz_role():
		frappe.throw(_("You are not authorized to view the question details."))

	from quiz_crm.quiz_crm.doctype.question.question import add_legacy_option_keys, get_question_options

	question_details = frappe.db.get_value("Question", question, ["question", "type", "multiple"], as_dict=1)
	if not question_details:
		return question_details
	# option texts and explanations only: weights reveal the answers to quiz takers
	question_details.options = [
		{"option": o.option, "explanation": o.explanation} for o in get_question_options(question)
	]
	return add_legacy_option_keys(question_details, question_details.options)


def generate_slug(title: str, doctype: str):
	result = frappe.get_all(doctype, fields=["name"])
	slugs = {row["name"] for row in result}
	return slugify(title, used_slugs=slugs)


def has_course_instructor_role(member: str = None):
	return frappe.db.get_value(
		"Has Role",
		{"parent": member or frappe.session.user, "role": "Course Creator"},
		"name",
	)


def has_moderator_role(member: str = None):
	return frappe.db.get_value(
		"Has Role",
		{"parent": member or frappe.session.user, "role": "Moderator"},
		"name",
	)


def has_quiz_role():
	return not set(QUIZ_ROLES).isdisjoint(frappe.get_roles())


def slugify(title: str, used_slugs: list = None):
	"""Converts title to a slug.

	If a list of used slugs is specified, it will make sure the generated slug
	is not one of them.

		>>> slugify("Hello World!")
		'hello-world'
		>>> slugify("Hello World!", ["hello-world"])
		'hello-world-2'
		>>> slugify("Hello World!", ["hello-world", "hello-world-2"])
		'hello-world-3'
	"""
	if not used_slugs:
		used_slugs = []

	slug = RE_SLUG_NOTALLOWED.sub("-", title.lower()).strip("-")
	used_slugs = set(used_slugs)

	if slug not in used_slugs:
		return slug

	count = 2
	while True:
		new_slug = f"{slug}-{count}"
		if new_slug not in used_slugs:
			return new_slug
		count = count + 1
