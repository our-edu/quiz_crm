import frappe

# LMS doctypes copied with the app that lead evaluation and the /quiz pages never use.
UNUSED_DOCTYPES = (
	"Badge",
	"Badge Assignment",
	"Batch Feedback",
	"Certificate Evaluation",
	"Certification",
	"Course Interest",
	"Course Review",
	"Education Detail",
	"Function",
	"Industry",
	"Lesson Note",
	"Live Class Participant",
	"Option",
	"Preferred Function",
	"Preferred Industry",
	"Scheduled Flow",
	"Skills",
	"User Skill",
	"Video Watch Duration",
	"Work Experience",
)


def execute():
	"""Remove the unused doctypes and their tables. Keep any doctype that another app owns
	on this site, and any table that has rows."""
	for doctype in UNUSED_DOCTYPES:
		module = frappe.db.get_value("DocType", doctype, "module")
		if module and module != "Quiz CRM":
			continue
		if _has_rows(doctype):
			print(f"Kept {doctype}: its table has rows")
			continue
		frappe.delete_doc("DocType", doctype, force=True, ignore_missing=True)
		frappe.db.sql_ddl(f"drop table if exists `tab{doctype}`")


def _has_rows(doctype):
	if not frappe.db.table_exists(doctype):
		return False
	return bool(frappe.db.sql(f"select 1 from `tab{doctype}` limit 1"))
