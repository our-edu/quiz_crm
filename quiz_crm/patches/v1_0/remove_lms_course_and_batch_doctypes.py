import os

import frappe
from frappe.modules import scrub

from quiz_crm.patches.v1_0.remove_unused_lms_doctypes import _has_rows

# The LMS course, batch, payment and settings doctypes. Lead evaluation only needs
# Quiz, Quiz Question, Question, Question Option, Quiz Submission and Quiz Result.
UNUSED_DOCTYPES = (
	"Assessment",
	"Assignment",
	"Assignment Submission",
	"Batch",
	"Batch Course",
	"Batch Enrollment",
	"Batch Timetable",
	"Category",
	"Certificate",
	"Certificate Request",
	"Chapter Reference",
	"Coupon",
	"Coupon Item",
	"Course",
	"Course Chapter",
	"Course Evaluator",
	"Course Instructor",
	"Course Lesson",
	"Course Progress",
	"Enrollment",
	"Evaluator Schedule",
	"Google Meet Settings",
	"Lesson Reference",
	"Live Class",
	"Payment",
	"Payment Country",
	"Program",
	"Program Course",
	"Program Member",
	"Programming Exercise",
	"Programming Exercise Submission",
	"Related Courses",
	"Settings",
	"Sidebar Item",
	"Source",
	"Test Case",
	"Test Case Submission",
	"Timetable Legend",
	"Timetable Template",
	"Zoom Settings",
)


def execute():
	"""Remove the unused doctypes and their tables. Keep a doctype that another
	installed app ships or owns (ERPNext's Batch, for example), and any table
	that has rows."""
	other_apps = [app for app in frappe.get_installed_apps() if app != "quiz_crm"]
	for doctype in UNUSED_DOCTYPES:
		module = frappe.db.get_value("DocType", doctype, "module")
		if module and module != "Quiz CRM":
			continue
		if _shipped_by(doctype, other_apps):
			continue
		if _has_rows(doctype):
			print(f"Kept {doctype}: its table has rows")
			continue
		frappe.delete_doc("DocType", doctype, force=True, ignore_missing=True)
		frappe.db.sql_ddl(f"drop table if exists `tab{doctype}`")


def _shipped_by(doctype, apps):
	"""Whether one of the apps has a doctype of this name in its code. The name
	clash can leave the record under Quiz CRM until that app syncs it back."""
	folder = scrub(doctype)
	for app in apps:
		for module in frappe.get_module_list(app):
			path = frappe.get_app_path(app, scrub(module), "doctype", folder, f"{folder}.json")
			if os.path.exists(path):
				return True
	return False
