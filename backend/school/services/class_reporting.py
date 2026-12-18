from decimal import Decimal
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

from school.models import (
    AssessmentResult,
    GradeLevel,
    Invoice,
    InvoiceAdjustment,
    LearningArea,
    SchoolProfile,
    StudentProfile,
    TermChoice,
    TermPublication,
    TermReport,
)
from school.services.finance import (
    invoice_balance,
    invoice_paid,
    invoice_total,
)
from school.services.reporting import build_pdf, build_report_story


ZERO = Decimal('0.00')


def _text(value):
    return escape(str(value or ''))


def parse_class_filters(params, include_term=False):
    try:
        year = int(params.get('academic_year'))
        if year < 2000 or year > 2100:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError('academic_year must be a number between 2000 and 2100.')

    grade = params.get('grade_level')
    if grade not in GradeLevel.values:
        raise ValueError('Select a valid grade_level.')

    stream = str(params.get('stream') or '').strip()
    if not stream:
        raise ValueError('stream is required.')

    term = params.get('term')
    if include_term and term not in TermChoice.values:
        raise ValueError('Select a valid term.')

    return {
        'academic_year': year,
        'grade_level': grade,
        'stream': stream,
        'term': term if include_term else None,
    }


def class_students(grade, stream):
    return (
        StudentProfile.objects.select_related('user')
        .filter(
            user__is_active=True,
            current_grade=grade,
            stream__iexact=stream,
        )
        .order_by('admission_number')
    )


def _learner_payload(student):
    return {
        'id': student.id,
        'admission_number': student.admission_number,
        'full_name': student.user.get_full_name() or student.user.username,
        'upi_number': student.upi_number,
        'guardian_name': student.guardian_name,
        'guardian_phone': student.guardian_phone,
        'grade_level': student.current_grade,
        'grade_display': student.get_current_grade_display(),
        'stream': student.stream,
    }


def class_list_payload(filters):
    school = SchoolProfile.load()
    generated_at = timezone.localtime(timezone.now())
    return {
        'school': {
            'name': school.name,
            'short_name': school.short_name,
            'motto': school.motto,
            'address': school.address,
            'phone': school.phone,
            'email': school.email,
        },
        'filters': filters,
        'generated_at': generated_at.isoformat(),
        'generation_date': generated_at.strftime('%d %B %Y'),
        'learners': [
            _learner_payload(student)
            for student in class_students(
                filters['grade_level'],
                filters['stream'],
            )
        ],
    }


def bulk_report_payload(filters):
    school = SchoolProfile.load()
    publication = TermPublication.objects.filter(
        grade_level=filters['grade_level'],
        stream__iexact=filters['stream'],
        academic_year=filters['academic_year'],
        term=filters['term'],
        is_published=True,
    ).exists()
    if not publication:
        raise PermissionError('Results for this class and term are not published.')

    students = list(class_students(filters['grade_level'], filters['stream']))
    learning_areas = list(
        LearningArea.objects.filter(grade_level=filters['grade_level'])
        .order_by('name')
    )
    generated_at = timezone.localtime(timezone.now())
    learners = []

    for student in students:
        results = list(
            AssessmentResult.objects.filter(
                student=student,
                academic_year=filters['academic_year'],
                term=filters['term'],
            )
            .select_related('learning_area')
            .order_by('learning_area__name')
        )
        result_area_ids = {result.learning_area_id for result in results}
        missing_areas = [
            area.name for area in learning_areas
            if area.id not in result_area_ids
        ]
        term_report = TermReport.objects.filter(
            student=student,
            grade_level=filters['grade_level'],
            academic_year=filters['academic_year'],
            term=filters['term'],
        ).first()
        learners.append({
            **_learner_payload(student),
            'results': [{
                'learning_area_id': result.learning_area_id,
                'learning_area_name': result.learning_area.name,
                'learning_area_code': result.learning_area.code,
                'formative_score': str(result.formative_score),
                'summative_score': str(result.summative_score),
                'total_score': str(result.total_score),
                'rubric_level': result.rubric_level,
                'facilitator_remark': result.facilitator_remark,
            } for result in results],
            'term_report': {
                'days_present': term_report.days_present,
                'total_days': term_report.total_days,
                'core_competencies_notes': term_report.core_competencies_notes,
                'co_curricular_notes': term_report.co_curricular_notes,
                'class_teacher_remark': term_report.class_teacher_remark,
                'headteacher_remark': term_report.headteacher_remark,
                'closing_date': (
                    term_report.closing_date.isoformat()
                    if term_report.closing_date else None
                ),
                'next_term_begins': (
                    term_report.next_term_begins.isoformat()
                    if term_report.next_term_begins else None
                ),
            } if term_report else None,
            'missing_learning_areas': missing_areas,
            'missing_term_report': term_report is None,
        })

    return {
        'school': {
            'name': school.name,
            'short_name': school.short_name,
            'motto': school.motto,
            'address': school.address,
            'phone': school.phone,
            'email': school.email,
        },
        'filters': filters,
        'generated_at': generated_at.isoformat(),
        'generation_date': generated_at.strftime('%d %B %Y'),
        'published': True,
        'learners': learners,
    }


def _calculated_invoice_status(invoice, paid, balance):
    if invoice.status == Invoice.Status.CANCELLED:
        return Invoice.Status.CANCELLED
    if balance <= ZERO:
        return Invoice.Status.PAID
    if paid > ZERO:
        return Invoice.Status.PARTIALLY_PAID
    return Invoice.Status.ISSUED


def class_fee_payload(filters):
    school = SchoolProfile.load()
    students = list(class_students(filters['grade_level'], filters['stream']))
    invoices = {
        invoice.learner_id: invoice
        for invoice in Invoice.objects.filter(
            learner__in=students,
            academic_year=filters['academic_year'],
            term=filters['term'],
        )
        .select_related('learner__user')
        .prefetch_related(
            'lines__allocations',
            'adjustments',
        )
    }

    total_invoiced = ZERO
    total_paid = ZERO
    total_outstanding = ZERO
    fully_paid = 0
    partial = 0
    unpaid = 0
    rows = []

    for student in students:
        invoice = invoices.get(student.id)
        if invoice is None:
            status = 'no_invoice'
            total = ZERO
            paid = ZERO
            balance = ZERO
            adjustments = []
            unpaid += 1
        else:
            total = invoice_total(invoice)
            paid = invoice_paid(invoice)
            balance = max(invoice_balance(invoice), ZERO)
            status = _calculated_invoice_status(invoice, paid, balance)
            adjustments = [{
                'type': adjustment.adjustment_type,
                'description': adjustment.description,
                'reason': adjustment.reason,
                'amount': str(adjustment.amount),
            } for adjustment in invoice.adjustments.all()]

            if invoice.status != Invoice.Status.CANCELLED:
                total_invoiced += total
                total_paid += paid
                total_outstanding += balance

            if status == Invoice.Status.PAID:
                fully_paid += 1
            elif status == Invoice.Status.PARTIALLY_PAID:
                partial += 1
            elif status == Invoice.Status.ISSUED:
                unpaid += 1

        rows.append({
            **_learner_payload(student),
            'invoice_id': invoice.id if invoice else None,
            'invoice_number': invoice.number if invoice else None,
            'invoice_status': status,
            'total_invoiced': str(total),
            'confirmed_paid': str(paid),
            'outstanding_balance': str(balance),
            'adjustments': adjustments,
        })

    generated_at = timezone.localtime(timezone.now())
    return {
        'school': {
            'name': school.name,
            'short_name': school.short_name,
            'motto': school.motto,
            'address': school.address,
            'phone': school.phone,
            'email': school.email,
        },
        'filters': filters,
        'generated_at': generated_at.isoformat(),
        'generation_date': generated_at.strftime('%d %B %Y'),
        'summary': {
            'total_invoiced': str(total_invoiced),
            'total_confirmed_payments': str(total_paid),
            'total_outstanding': str(total_outstanding),
            'fully_paid_count': fully_paid,
            'partial_payment_count': partial,
            'unpaid_balance_count': unpaid,
        },
        'learners': rows,
    }


def build_class_list_pdf(data):
    styles = getSampleStyleSheet()
    school = data['school']
    filters = data['filters']
    story = [
        Paragraph(_text(school['name']), styles['Title']),
        Paragraph(_text(school['motto']), styles['Heading2']),
        Paragraph(
            f"{_text(school['address'])} | {_text(school['phone'])} | "
            f"{_text(school['email'])}",
            styles['Normal'],
        ),
        Spacer(1, 12),
        Paragraph(
            f"Class List - {_text(filters['grade_level'])} {_text(filters['stream'])}<br/>"
            f"Academic year: {_text(filters['academic_year'])} | "
            f"Generated: {_text(data['generation_date'])}",
            styles['Heading3'],
        ),
        Spacer(1, 12),
    ]
    table_data = [['Admission', 'Learner', 'UPI', 'Guardian', 'Phone']]
    for learner in data['learners']:
        table_data.append([
            _text(learner['admission_number']),
            _text(learner['full_name']),
            _text(learner['upi_number'] or 'Not available'),
            _text(learner['guardian_name'] or 'Not available'),
            _text(learner['guardian_phone'] or 'Not available'),
        ])
    if len(table_data) == 1:
        table_data.append(['', 'No active learners found', '', '', ''])
    table = Table(table_data, repeatRows=1, colWidths=[85, 150, 80, 120, 90])
    table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
    ]))
    story.append(table)
    return build_pdf(story)


def build_bulk_report_pdf(data):
    school = data['school']
    filters = data['filters']
    story = []
    for index, learner in enumerate(data['learners']):
        if index:
            story.append(PageBreak())
        profile = StudentProfile.objects.select_related('user').get(pk=learner['id'])
        results = AssessmentResult.objects.filter(
            student=profile,
            academic_year=filters['academic_year'],
            term=filters['term'],
        ).select_related('learning_area').order_by('learning_area__name')
        term_report = TermReport.objects.filter(
            student=profile,
            grade_level=filters['grade_level'],
            academic_year=filters['academic_year'],
            term=filters['term'],
        ).first()
        story.extend(build_report_story(
            profile,
            filters['academic_year'],
            filters['term'],
            SchoolProfile.load(),
            results,
            term_report,
        ))
    if not story:
        styles = getSampleStyleSheet()
        story.extend([
            Paragraph(_text(school['name']), styles['Title']),
            Paragraph(_text(school['motto']), styles['Heading2']),
            Paragraph(
                f"{_text(school['address'])} | {_text(school['phone'])} | "
                f"{_text(school['email'])}",
                styles['Normal'],
            ),
            Spacer(1, 12),
            Paragraph(
                f"No active learners found for {_text(filters['grade_level'])} "
                f"{_text(filters['stream'])}.",
                styles['Heading2'],
            ),
        ])
    return build_pdf(story)


def build_class_fee_pdf(data):
    styles = getSampleStyleSheet()
    school = data['school']
    filters = data['filters']
    summary = data['summary']
    story = [
        Paragraph(_text(school['name']), styles['Title']),
        Paragraph(_text(school['motto']), styles['Heading2']),
        Paragraph(
            f"{_text(school['address'])} | {_text(school['phone'])} | "
            f"{_text(school['email'])}",
            styles['Normal'],
        ),
        Spacer(1, 12),
        Paragraph(
            f"Class Fee Report - {_text(filters['grade_level'])} "
            f"{_text(filters['stream'])}<br/>"
            f"{_text(filters['term'])} {_text(filters['academic_year'])} | "
            f"Generated: {_text(data['generation_date'])}",
            styles['Heading3'],
        ),
        Spacer(1, 12),
        Paragraph(
            f"Total invoiced: {_text(summary['total_invoiced'])} | "
            f"Confirmed payments: {_text(summary['total_confirmed_payments'])} | "
            f"Outstanding: {_text(summary['total_outstanding'])}<br/>"
            f"Fully paid: {_text(summary['fully_paid_count'])} | "
            f"Partial: {_text(summary['partial_payment_count'])} | "
            f"Unpaid: {_text(summary['unpaid_balance_count'])}",
            styles['Normal'],
        ),
        Spacer(1, 12),
    ]
    table_data = [[
        'Admission', 'Learner', 'Invoiced', 'Paid', 'Outstanding', 'Status'
    ]]
    for learner in data['learners']:
        table_data.append([
            _text(learner['admission_number']),
            _text(learner['full_name']),
            _text(learner['total_invoiced']),
            _text(learner['confirmed_paid']),
            _text(learner['outstanding_balance']),
            _text(learner['invoice_status']),
        ])
    if len(table_data) == 1:
        table_data.append(['', 'No active learners found', '', '', '', ''])
    table = Table(table_data, repeatRows=1, colWidths=[85, 150, 70, 70, 80, 80])
    table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
    ]))
    story.append(table)
    return build_pdf(story)
