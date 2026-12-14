# Copyright (c) 2021, FOSS United and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, comma_and, cstr, flt, strip_html

from quiz_crm.quiz_crm.utils import generate_slug


class Quiz(Document):
	def validate(self):
		self.validate_duplicate_questions()
		self.validate_limit()
		self.calculate_total_marks()
		self.validate_open_ended_questions()

	def validate_duplicate_questions(self):
		questions = [row.question for row in self.questions]
		rows = [i + 1 for i, x in enumerate(questions) if questions.count(x) > 1]
		if len(rows):
			frappe.throw(_("Rows {0} have the duplicate questions.").format(frappe.bold(comma_and(rows))))

	def validate_limit(self):
		if not self.shuffle_questions and self.limit_questions_to:
			self.limit_questions_to = 0

		if self.limit_questions_to and cint(self.limit_questions_to) >= len(self.questions):
			frappe.throw(_("Limit cannot be greater than or equal to the number of questions in the quiz."))

		if self.limit_questions_to and cint(self.limit_questions_to) < len(self.questions):
			marks = [question.marks for question in self.questions]
			if len(set(marks)) > 1:
				frappe.throw(_("All questions should have the same marks if the limit is set."))

	def calculate_total_marks(self):
		if len(self.questions) == 0:
			self.total_marks = 0
			self.passing_percentage = 100
			return

		if self.limit_questions_to:
			self.total_marks = sum(
				question.marks for question in self.questions[: cint(self.limit_questions_to)]
			)
		else:
			self.total_marks = sum(cint(question.marks) for question in self.questions)

	def validate_open_ended_questions(self):
		types = [question.type for question in self.questions]
		types = set(types)

		if "Open Ended" in types:
			if len(types) == 1:
				self.show_answers = 0
			elif not self.full_mark_open_ended:
				# mixed quizzes are only allowed when open ended answers are auto-graded;
				# otherwise they would need manual review alongside auto-scored questions
				frappe.throw(
					_(
						"If you want open ended questions then make sure each question in the quiz is of open ended type, or enable {0}."
					).format(frappe.bold(_("Full Mark to Open-ended")))
				)

	def autoname(self):
		if not self.name:
			self.name = generate_slug(self.title, "Quiz")


def open_ended_marks(answer, max_marks) -> float:
	"""Marks for an open ended answer on a quiz with "Full Mark to Open-ended": the
	full marks when anything was answered (ignoring empty HTML from the editor),
	zero otherwise."""
	if isinstance(answer, (list, tuple)):
		answer = " ".join(cstr(a) for a in answer)
	has_answer = bool(strip_html(cstr(answer)).strip()) or "<img" in cstr(answer)
	return flt(max_marks) if has_answer else 0.0


def calculate_weighted_marks(question_name: str, selected_answers: list, max_marks) -> float:
	"""Marks earned for the selected option texts: each selected option adds its
	weight (a percentage of the question's marks, or points), capped at the
	question's marks so several selected options can't exceed them."""
	from quiz_crm.quiz_crm.doctype.question.question import get_question_options

	weight_type = frappe.db.get_value("Question", question_name, "weight_type") or "Percentage"
	earned = 0.0
	for option in get_question_options(question_name):
		if option.option and option.option in selected_answers:
			weight = flt(option.weight)
			earned += weight if weight_type == "Points" else (weight / 100.0) * flt(max_marks)
	return min(earned, flt(max_marks)) if flt(max_marks) > 0 else earned
