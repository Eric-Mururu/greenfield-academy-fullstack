from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from .models import StudentProfile, AssessmentResult, TermReport, TermPublication, SchoolProfile, ClassTeacherAssignment
from .permissions import IsParent, IsSchoolAdmin, get_role, ADMIN
from .services.dashboard import build_dashboard
from .permissions import IsTeacher
from .services.reporting import build_pdf, build_report_story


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

        story = build_report_story(profile, year, term, school, results, report)
        response = HttpResponse(build_pdf(story), content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="{profile.admission_number}-{term}-{year}.pdf"'
        return response
