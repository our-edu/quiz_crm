"""Lead evaluation endpoints, called from the CRM lead page's Evaluation tab."""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt


@frappe.whitelist()
def get_evaluation_data(quiz_name: str, submission_name: str = None):
    """Return quiz questions with full details and, if provided, the existing
    submission answers so the frontend can pre-populate the form."""
    from quiz_crm.quiz_crm.doctype.question.question import add_legacy_option_keys, get_question_options

    try:
        quiz = frappe.get_doc("Quiz", quiz_name)
    except frappe.DoesNotExistError:
        frappe.throw(_("Evaluation template {0} not found").format(quiz_name))

    raw_questions = quiz.questions

    questions = []
    for q in raw_questions:
        qd = frappe.db.get_value(
            "Question",
            q.question,
            ["name", "question", "type", "multiple"],
            as_dict=1,
        )
        if qd:
            qd["marks"] = q.marks
            qd["options"] = [o.option for o in get_question_options(q.question)]
            add_legacy_option_keys(qd, [{"option": o} for o in qd["options"]])
            questions.append(qd)

    # Build an answer map from an existing submission
    answers = {}
    submission_score = None
    if submission_name:
        result_rows = frappe.get_all(
            "Quiz Result",
            filters={"parent": submission_name},
            fields=["question_name", "answer"],
        )
        answers = {r.question_name: r.answer for r in result_rows}
        submission_score = frappe.db.get_value(
            "Quiz Submission",
            submission_name,
            ["score", "score_out_of", "percentage"],
            as_dict=1,
        )

    return {"quiz": quiz, "questions": questions, "answers": answers, "submission_score": submission_score}


@frappe.whitelist()
def save_evaluation(quiz_name: str, lead_name: str, answers: str, submission_name: str = None):
    """Create a new Quiz Submission (or update an existing one) and link it
    to a CRM Lead via the custom_submission field.

    ``answers`` is a JSON-encoded list:
      [{"question_name": "<Question name>", "answer": "<answer text>"}, ...]
    """
    from quiz_crm.quiz_crm.doctype.quiz.quiz import calculate_weighted_marks

    answers_list = json.loads(answers) if isinstance(answers, str) else answers

    # Fetch quiz details for scoring
    quiz_details = frappe.db.get_value(
        "Quiz",
        quiz_name,
        ["total_marks", "passing_percentage"],
        as_dict=1,
    )
    score_out_of = cint(quiz_details.total_marks) if quiz_details else 0
    passing_percentage = flt(
        quiz_details.passing_percentage) if quiz_details else 0

    # Build scored result rows
    result_rows = _build_evaluation_results(
        quiz_name, answers_list, calculate_weighted_marks)

    if submission_name:
        submission = frappe.get_doc("Quiz Submission", submission_name)
        submission.result = []
        for row in result_rows:
            submission.append("result", row)
        submission.score_out_of = score_out_of
        submission.save(ignore_permissions=True)
    else:
        submission = frappe.new_doc("Quiz Submission")
        submission.update(
            {
                "quiz": quiz_name,
                "result": result_rows,
                "score": 0,
                "score_out_of": score_out_of,
                "member": frappe.session.user,
                "percentage": 0,
                "passing_percentage": passing_percentage,
            }
        )
        submission.save(ignore_permissions=True)

    # Link the new submission to the CRM Lead using doc.save()
    lead_doc = frappe.get_doc("CRM Lead", lead_name)
    lead_doc.custom_submission = submission.name
    lead_doc.custom_evaluation_template = quiz_name
    # change the lead status
    lead_statuses = set(frappe.get_all("CRM Lead Status", pluck="name"))
    if submission.percentage >= passing_percentage:
        if "Qualified" in lead_statuses:
            lead_doc.status = "Qualified"
    else:
        if "Unqualified" in lead_statuses:
            lead_doc.lost_reason = "Poor Fit"
            lead_doc.lost_notes = "Failed in Evaluation"
            lead_doc.status = "Unqualified"
    lead_doc.save(ignore_permissions=True)

    return {"submission": submission.name}


def _build_evaluation_results(quiz_name: str, answers_list: list, calculate_weighted_marks) -> list:
    """Score each answer and return a list of Quiz Result row dicts."""
    from quiz_crm.quiz_crm.doctype.quiz.quiz import open_ended_marks

    result_rows = []
    full_mark_open_ended = cint(frappe.db.get_value("Quiz", quiz_name, "full_mark_open_ended"))

    for item in answers_list:
        question_name = item["question_name"]
        raw_answer = item.get("answer") or ""

        # Look up the question's entry in the quiz to get marks and type
        qq = frappe.db.get_value(
            "Quiz Question",
            {"parent": quiz_name, "question": question_name},
            ["marks", "type"],
            as_dict=1,
        )
        if not qq:
            # Question not found in quiz — store with 0 marks
            result_rows.append(
                {
                    "question_name": question_name,
                    "question": item.get("question", ""),
                    "answer": raw_answer,
                    "is_correct": 0,
                    "marks": 0,
                    "marks_out_of": cint(0),
                }
            )
            continue

        max_marks = flt(qq.marks)
        q_type = qq.type or "Open Ended"

        if q_type == "Choices":
            # Answer may be comma-separated (multi-select) or a single value
            selected = [a.strip() for a in raw_answer.split(",") if a.strip()]
            earned = calculate_weighted_marks(
                question_name, selected, max_marks)
            result_rows.append(
                {
                    "question_name": question_name,
                    "question": item.get("question", ""),
                    "answer": raw_answer,
                    "is_correct": 1 if earned > 0 else 0,
                    "marks": earned,
                    "marks_out_of": cint(max_marks),
                }
            )
        elif q_type == "Open Ended" and full_mark_open_ended:
            # Quiz grants full marks to any non-empty open ended answer
            earned = open_ended_marks(raw_answer, max_marks)
            result_rows.append(
                {
                    "question_name": question_name,
                    "question": item.get("question", ""),
                    "answer": raw_answer,
                    "is_correct": 1 if earned > 0 else 0,
                    "marks": earned,
                    "marks_out_of": cint(max_marks),
                }
            )
        else:
            # User Input / Open Ended — store the text answer with 0 auto-score
            result_rows.append(
                {
                    "question_name": question_name,
                    "question": item.get("question", ""),
                    "answer": raw_answer,
                    "is_correct": 0,
                    "marks": 0,
                    "marks_out_of": cint(max_marks),
                }
            )

    return result_rows
