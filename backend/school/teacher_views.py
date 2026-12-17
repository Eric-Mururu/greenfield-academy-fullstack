from django.db import transaction
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AssessmentResult,
    ClassTeacherAssignment,
    LearningArea,
    SchoolProfile,
    StudentProfile,
    SubjectAssignment,
    TermChoice,
)
from .permissions import ADMIN, IsTeacher, get_role


def _full_name(user):
    return user.get_full_name() or user.username


def _teaches(user, learning_area, stream, academic_year):
    if get_role(user) == ADMIN:
        return True
    return SubjectAssignment.objects.filter(
        teacher=user.staff_profile,
        learning_area=learning_area,
        stream__iexact=stream,
        academic_year=academic_year,
    ).exists()


class TeacherAssignmentsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    def get(self, request):
        is_admin = get_role(request.user) == ADMIN
        subjects = SubjectAssignment.objects.select_related('learning_area')
        classes = ClassTeacherAssignment.objects.all()
        if not is_admin:
            subjects = subjects.filter(teacher=request.user.staff_profile)
            classes = classes.filter(teacher=request.user.staff_profile)

        year_param = request.query_params.get('academic_year')
        if year_param:
            try:
                year = int(year_param)
            except ValueError:
                return Response({'message': 'academic_year must be a number.'}, status=400)
        else:
            year = SchoolProfile.load().current_academic_year

        if year is not None:
            subjects = subjects.filter(academic_year=year)
            classes = classes.filter(academic_year=year)

        return Response({
            'academic_year': year,
            'subject_assignments': [{
                'learning_area_id': s.learning_area_id,
                'learning_area_name': s.learning_area.name,
                'learning_area_code': s.learning_area.code,
                'grade_level': s.learning_area.grade_level,
                'grade_display': s.learning_area.get_grade_level_display(),
                'stream': s.stream,
            } for s in subjects],
            'class_assignments': [{
                'grade_level': c.grade_level,
                'grade_display': c.get_grade_level_display(),
                'stream': c.stream,
            } for c in classes],
        })


class ResultRowSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    formative_score = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=100,
        allow_null=True, required=False,
    )
    summative_score = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=100,
        allow_null=True, required=False,
    )
    facilitator_remark = serializers.CharField(allow_blank=True, required=False, max_length=500)

    def validate(self, attrs):
        formative = attrs.get('formative_score')
        summative = attrs.get('summative_score')
        if (formative is None) != (summative is None):
            raise serializers.ValidationError(
                'Enter both the formative and the summative score, or leave both empty.'
            )
        return attrs


class ResultsEntrySerializer(serializers.Serializer):
    learning_area = serializers.PrimaryKeyRelatedField(queryset=LearningArea.objects.all())
    stream = serializers.CharField(max_length=30)
    academic_year = serializers.IntegerField(min_value=2000, max_value=2100)
    term = serializers.ChoiceField(choices=TermChoice.choices)
    results = ResultRowSerializer(many=True, allow_empty=False)


def _class_students(learning_area, stream):
    return (
        StudentProfile.objects.select_related('user')
        .filter(current_grade=learning_area.grade_level, stream__iexact=stream)
        .order_by('admission_number')
    )


def _class_sheet(learning_area, stream, academic_year, term):
    students = list(_class_students(learning_area, stream))
    existing = {
        r.student_id: r
        for r in AssessmentResult.objects.filter(
            learning_area=learning_area,
            academic_year=academic_year,
            term=term,
            student__in=students,
        )
    }
    rows = []
    for student in students:
        result = existing.get(student.id)
        rows.append({
            'student_id': student.id,
            'admission_number': student.admission_number,
            'full_name': _full_name(student.user),
            'formative_score': float(result.formative_score) if result else None,
            'summative_score': float(result.summative_score) if result else None,
            'total_score': float(result.total_score) if result else None,
            'rubric_level': result.rubric_level if result else None,
            'facilitator_remark': result.facilitator_remark if result else '',
        })
    return {
        'learning_area': {
            'id': learning_area.id,
            'name': learning_area.name,
            'code': learning_area.code,
            'grade_level': learning_area.grade_level,
            'grade_display': learning_area.get_grade_level_display(),
        },
        'stream': stream,
        'academic_year': academic_year,
        'term': term,
        'students': rows,
    }


class ResultsEntryView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    def get(self, request):
        params = request.query_params
        try:
            learning_area = LearningArea.objects.get(pk=params.get('learning_area'))
            academic_year = int(params.get('academic_year'))
        except (LearningArea.DoesNotExist, TypeError, ValueError):
            return Response({'message': 'Please provide a valid learning_area and academic_year.'}, status=400)
        stream = (params.get('stream') or '').strip()
        term = params.get('term')
        if not stream or term not in TermChoice.values:
            return Response(
                {'message': 'Please provide a stream and a valid term (TERM_1, TERM_2 or TERM_3).'},
                status=400,
            )
        if not _teaches(request.user, learning_area, stream, academic_year):
            return Response(
                {'message': 'You are not assigned to teach this learning area for this class.'},
                status=403,
            )
        return Response(_class_sheet(learning_area, stream, academic_year, term))

    def post(self, request):
        serializer = ResultsEntrySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'message': 'Please correct the highlighted scores.', 'errors': serializer.errors},
                status=400,
            )
        data = serializer.validated_data
        learning_area = data['learning_area']
        stream = data['stream'].strip()
        academic_year = data['academic_year']
        term = data['term']

        if not _teaches(request.user, learning_area, stream, academic_year):
            return Response(
                {'message': 'You are not assigned to teach this learning area for this class.'},
                status=403,
            )

        students = {s.id: s for s in _class_students(learning_area, stream)}
        unknown = [row['student_id'] for row in data['results'] if row['student_id'] not in students]
        if unknown:
            return Response({
                'message': 'Some students are not in this class.',
                'errors': {'student_ids_not_in_class': unknown},
            }, status=400)

        saved = 0
        with transaction.atomic():
            for row in data['results']:
                if row.get('formative_score') is None:
                    continue
                AssessmentResult.objects.update_or_create(
                    student=students[row['student_id']],
                    learning_area=learning_area,
                    academic_year=academic_year,
                    term=term,
                    defaults={
                        'grade_level': learning_area.grade_level,
                        'formative_score': row['formative_score'],
                        'summative_score': row['summative_score'],
                        'facilitator_remark': row.get('facilitator_remark', ''),
                    },
                )
                saved += 1

        sheet = _class_sheet(learning_area, stream, academic_year, term)
        sheet['message'] = f'Saved {saved} result(s).'
        sheet['saved_count'] = saved
        return Response(sheet)
