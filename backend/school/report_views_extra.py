from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO

from .models import StudentProfile, AssessmentResult, TermReport, TermPublication, SchoolProfile, ClassTeacherAssignment
from .permissions import IsParent, IsSchoolAdmin, get_role, ADMIN
from .services.dashboard import build_dashboard
from .permissions import IsTeacher


class ParentChildrenView(APIView):
    permission_classes = [IsAuthenticated, IsParent]

    def get(self, request):
        parent = request.user.parent_profile
        return Response({'children': [
            {
                'id': child.id,
                'full_name': child.user.get_full_name() or child.user.username,
                'admission_number': child.admission_number,
                'grade_display': child.get_current_grade_display(),
                'stream': child.stream,
            }
            for child in parent.children.select_related('user')
        ]})


class ParentChildDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsParent]

    def get(self, request, student_id):
        profile = request.user.parent_profile.children.select_related('user').filter(pk=student_id).first()
        if not profile:
            return Response({'message': 'Student not found.'}, status=404)
        return Response(build_dashboard(profile, request.query_params, published_only=True))


def _published(profile, year, term):
    return TermPublication.objects.filter(
        grade_level=profile.current_grade,
        stream__iexact=profile.stream,
        academic_year=year,
        term=term,
        is_published=True,
    ).exists()


class StudentReportPdfView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        year = request.query_params.get('academic_year')
        term = request.query_params.get('term')
        try:
            year = int(year)
        except (TypeError, ValueError):
            return Response({'message': 'academic_year and term are required.'}, status=400)
        profile = StudentProfile.objects.select_related('user').filter(pk=student_id).first()
        if not profile:
            return Response({'message': 'Student not found.'}, status=404)

        role = get_role(request.user)
        allowed = role == ADMIN
        if role == 'STUDENT':
            allowed = getattr(request.user, 'student_profile', None) == profile
        elif role == 'PARENT':
            allowed = request.user.parent_profile.children.filter(pk=profile.pk).exists()
        elif role == 'TEACHER':
            allowed = ClassTeacherAssignment.objects.filter(
                teacher=request.user.staff_profile,
                grade_level=profile.current_grade,
                stream__iexact=profile.stream,
                academic_year=year,
            ).exists()
        if not allowed:
            return Response({'message': 'You do not have permission to view this report.'}, status=403)
        if role in ('STUDENT', 'PARENT') and not _published(profile, year, term):
            return Response({'message': 'This report is not published.'}, status=403)

        school = SchoolProfile.load()
        results = AssessmentResult.objects.filter(
            student=profile, academic_year=year, term=term,
        ).select_related('learning_area')
        report = TermReport.objects.filter(
            student=profile, academic_year=year, term=term,
        ).first()

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = [
            Paragraph(school.name, styles['Title']),
            Paragraph(school.motto or '', styles['Heading2']),
            Paragraph(f"{school.address} | {school.phone} | {school.email}", styles['Normal']),
            Spacer(1, 12),
            Paragraph(
                f"Learner: {profile.user.get_full_name() or profile.user.username}<br/>"
                f"Admission: {profile.admission_number} | UPI: {profile.upi_number}<br/>"
                f"{profile.get_current_grade_display()} {profile.stream} | {term} {year}",
                styles['Normal'],
            ),
            Spacer(1, 12),
        ]
        table_data = [['Learning Area', 'Formative', 'Summative', 'Total', 'Rubric', 'Remark']]
        total = 0
        for result in results:
            table_data.append([
                result.learning_area.name,
                str(result.formative_score),
                str(result.summative_score),
                str(result.total_score),
                result.rubric_level,
                result.facilitator_remark,
            ])
            total += float(result.total_score)
        average = total / len(table_data[1:]) if table_data[1:] else 0
        table = Table(table_data, repeatRows=1, colWidths=[100, 55, 55, 45, 40, 150])
        table.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
        ]))
        story.extend([
            table,
            Spacer(1, 12),
            Paragraph(f"Overall average: {average:.2f}", styles['Heading3']),
            Paragraph(
                f"Attendance: {report.days_present if report else 0}/{report.total_days if report else 0}",
                styles['Normal'],
            ),
            Paragraph(f"Core competencies: {report.core_competencies_notes if report else ''}", styles['Normal']),
            Paragraph(f"Co-curricular: {report.co_curricular_notes if report else ''}", styles['Normal']),
            Paragraph(f"Class teacher: {report.class_teacher_remark if report else ''}", styles['Normal']),
            Paragraph(f"Headteacher: {report.headteacher_remark if report else ''}", styles['Normal']),
            Paragraph(
                f"Closing date: {report.closing_date if report else 'N/A'} | Next term: {report.next_term_begins if report else 'N/A'}",
                styles['Normal'],
            ),
            Spacer(1, 24),
            Paragraph("Class Teacher Signature: ____________________", styles['Normal']),
            Paragraph("Headteacher Signature / Stamp: ____________________", styles['Normal']),
        ])
        doc.build(story)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="{profile.admission_number}-{term}-{year}.pdf"'
        return response
