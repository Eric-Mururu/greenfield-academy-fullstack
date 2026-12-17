from django.db import transaction
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from .models import (
    AssessmentResult, ClassTeacherAssignment, LearningArea, StudentProfile,
    TermPublication, TermReport,
)
from .permissions import IsSchoolAdmin, IsTeacher, get_role, ADMIN


class ClassReportsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    def get(self, request):
        return self._respond(request)

    def put(self, request):
        return self._respond(request, save=True)

    def _respond(self, request, save=False):
        grade = request.query_params.get('grade_level') or (request.data.get('grade_level') if save else None)
        stream = request.query_params.get('stream') or (request.data.get('stream') if save else None)
        year = request.query_params.get('academic_year') or (request.data.get('academic_year') if save else None)
        term = request.query_params.get('term') or (request.data.get('term') if save else None)
        try:
            year = int(year)
        except (TypeError, ValueError):
            return Response({'message': 'Valid grade_level, stream, academic_year and term are required.'}, status=400)

        if get_role(request.user) != ADMIN and not ClassTeacherAssignment.objects.filter(
            teacher=request.user.staff_profile, grade_level=grade, stream__iexact=stream,
            academic_year=year,
        ).exists():
            return Response({'message': 'You are not the class teacher for this class.'}, status=403)

        students = StudentProfile.objects.select_related('user').filter(
            current_grade=grade, stream__iexact=stream,
        ).order_by('admission_number')
        reports = {
            r.student_id: r for r in TermReport.objects.filter(
                grade_level=grade, academic_year=year, term=term, student__in=students,
            )
        }
        if save:
            rows = request.data.get('reports', [])
            known = {s.id: s for s in students}
            unknown = [row['student_id'] for row in rows if row.get('student_id') not in known]
            if unknown:
                return Response({'message': 'Some students are not in this class.', 'errors': {'student_ids_not_in_class': unknown}}, status=400)
            with transaction.atomic():
                for row in rows:
                    TermReport.objects.update_or_create(
                        student=known[row['student_id']], grade_level=grade,
                        academic_year=year, term=term,
                        defaults={
                            'days_present': row.get('days_present', 0),
                            'total_days': row.get('total_days', 0),
                            'core_competencies_notes': row.get('core_competencies_notes', ''),
                            'co_curricular_notes': row.get('co_curricular_notes', ''),
                            'class_teacher_remark': row.get('class_teacher_remark', ''),
                        },
                    )
            reports = {
                r.student_id: r for r in TermReport.objects.filter(
                    grade_level=grade, academic_year=year, term=term, student__in=students,
                )
            }

        return Response({
            'grade_level': grade,
            'stream': stream,
            'academic_year': year,
            'term': term,
            'students': [{
                'student_id': s.id,
                'admission_number': s.admission_number,
                'full_name': s.user.get_full_name() or s.user.username,
                'days_present': reports.get(s.id).days_present if reports.get(s.id) else 0,
                'total_days': reports.get(s.id).total_days if reports.get(s.id) else 0,
                'core_competencies_notes': reports.get(s.id).core_competencies_notes if reports.get(s.id) else '',
                'co_curricular_notes': reports.get(s.id).co_curricular_notes if reports.get(s.id) else '',
                'class_teacher_remark': reports.get(s.id).class_teacher_remark if reports.get(s.id) else '',
            } for s in students],
        })


class HeadteacherRemarksView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def put(self, request):
        student_id = request.data.get('student_id')
        grade = request.data.get('grade_level')
        stream = request.data.get('stream')
        year = request.data.get('academic_year')
        term = request.data.get('term')
        students = StudentProfile.objects.all()
        if student_id:
            students = students.filter(pk=student_id)
        else:
            students = students.filter(current_grade=grade, stream__iexact=stream)
        count = 0
        with transaction.atomic():
            for student in students:
                report, _ = TermReport.objects.get_or_create(
                    student=student, grade_level=student.current_grade,
                    academic_year=year, term=term,
                )
                report.headteacher_remark = request.data.get('headteacher_remark', '')
                report.closing_date = request.data.get('closing_date') or report.closing_date
                report.next_term_begins = request.data.get('next_term_begins') or report.next_term_begins
                report.save()
                count += 1
        return Response({'message': f'Updated {count} report(s).', 'saved_count': count})


class PublishResultsView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request):
        grade = request.data.get('grade_level')
        stream = request.data.get('stream')
        year = request.data.get('academic_year')
        term = request.data.get('term')
        publish = request.data.get('is_published', True)
        if not all([grade, stream, year, term]):
            return Response({'message': 'grade_level, stream, academic_year and term are required.'}, status=400)
        students = StudentProfile.objects.filter(current_grade=grade, stream__iexact=stream)
        learning_areas = LearningArea.objects.filter(grade_level=grade)
        missing = []
        for student in students:
            existing = set(AssessmentResult.objects.filter(
                student=student, learning_area__in=learning_areas,
                academic_year=year, term=term,
            ).values_list('learning_area__name', flat=True))
            for area in learning_areas:
                if area.name not in existing:
                    missing.append({'student_id': student.id, 'admission_number': student.admission_number, 'learning_area': area.name})
        if publish and missing:
            return Response({
                'message': 'Cannot publish incomplete results.',
                'errors': {'missing_results': missing},
            }, status=400)
        publication, _ = TermPublication.objects.update_or_create(
            grade_level=grade, stream=stream, academic_year=year, term=term,
            defaults={
                'is_published': bool(publish),
                'published_at': timezone.now() if publish else None,
                'published_by': request.user,
            },
        )
        return Response({
            'message': 'Results published.' if publish else 'Results unpublished.',
            'is_published': publication.is_published,
        })
