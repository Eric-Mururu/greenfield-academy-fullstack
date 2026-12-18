from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _text(value):
    return escape(str(value or ''))


def build_report_story(profile, academic_year, term, school, results, term_report):
    styles = getSampleStyleSheet()
    story = [
        Paragraph(_text(school.name), styles['Title']),
        Paragraph(_text(school.motto or ''), styles['Heading2']),
        Paragraph(
            f"{_text(school.address)} | {_text(school.phone)} | {_text(school.email)}",
            styles['Normal'],
        ),
        Spacer(1, 12),
        Paragraph(
            f"Learner: {_text(profile.user.get_full_name() or profile.user.username)}<br/>"
            f"Admission: {_text(profile.admission_number)} | "
            f"UPI: {_text(profile.upi_number or 'Not available')}<br/>"
            f"{_text(profile.get_current_grade_display())} {_text(profile.stream)} | "
            f"{_text(term)} {_text(academic_year)}",
            styles['Normal'],
        ),
        Spacer(1, 12),
    ]

    table_data = [
        ['Learning Area', 'Formative', 'Summative', 'Total', 'Rubric', 'Remark']
    ]
    total = 0
    for result in results:
        table_data.append([
            _text(result.learning_area.name),
            str(result.formative_score),
            str(result.summative_score),
            str(result.total_score),
            _text(result.rubric_level),
            _text(result.facilitator_remark or 'Not available'),
        ])
        total += float(result.total_score)

    if len(table_data) == 1:
        story.append(Paragraph(
            'No assessment results are available for this published term.',
            styles['Heading3'],
        ))
    else:
        table = Table(table_data, repeatRows=1, colWidths=[100, 55, 55, 45, 40, 150])
        table.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
        ]))
        story.append(table)

    average = total / (len(table_data) - 1) if len(table_data) > 1 else 0
    story.extend([
        Spacer(1, 12),
        Paragraph(f"Overall average: {average:.2f}", styles['Heading3']),
        Paragraph(
            "Attendance: "
            f"{term_report.days_present}/{term_report.total_days}"
            if term_report else "Attendance: Not available",
            styles['Normal'],
        ),
        Paragraph(
            "Core competencies: "
            f"{_text(term_report.core_competencies_notes or 'Not available')}"
            if term_report else "Core competencies: Not available",
            styles['Normal'],
        ),
        Paragraph(
            "Co-curricular: "
            f"{_text(term_report.co_curricular_notes or 'Not available')}"
            if term_report else "Co-curricular: Not available",
            styles['Normal'],
        ),
        Paragraph(
            "Class teacher: "
            f"{_text(term_report.class_teacher_remark or 'Not available')}"
            if term_report else "Class teacher: Not available",
            styles['Normal'],
        ),
        Paragraph(
            "Headteacher: "
            f"{_text(term_report.headteacher_remark or 'Not available')}"
            if term_report else "Headteacher: Not available",
            styles['Normal'],
        ),
        Paragraph(
            "Closing date: "
            f"{_text(term_report.closing_date or 'Not available')} | "
            "Next term begins: "
            f"{_text(term_report.next_term_begins or 'Not available')}"
            if term_report else "Closing date: Not available | Next term begins: Not available",
            styles['Normal'],
        ),
        Spacer(1, 24),
        Paragraph("Class Teacher Signature: ____________________", styles['Normal']),
        Paragraph("Headteacher Signature / Stamp: ____________________", styles['Normal']),
    ])
    return story


def build_pdf(story):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    doc.build(story)
    return buffer.getvalue()
