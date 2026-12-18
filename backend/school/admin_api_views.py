from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.crypto import get_random_string
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AdmissionApplication, AssessmentResult, ClassTeacherAssignment, GradeLevel,
    LearningArea, ParentProfile, SchoolProfile, StaffProfile, StudentProfile,
    SubjectAssignment, TermChoice, TermPublication, UserSecurity,
)
from .permissions import IsSchoolAdmin


class ApplicationListView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        qs = AdmissionApplication.objects.all()
        status_filter = request.query_params.get('status')
        grade = request.query_params.get('grade')
        search = request.query_params.get('search')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if grade:
            qs = qs.filter(grade_applying_for=grade)
        if search:
            qs = qs.filter(student_full_name__icontains=search)
        return Response({'applications': [{
            'id': app.id,
            'student_full_name': app.student_full_name,
            'date_of_birth': app.date_of_birth,
            'grade_applying_for': app.grade_applying_for,
            'parent_full_name': app.parent_full_name,
            'parent_email': app.parent_email,
            'parent_phone': app.parent_phone,
            'previous_school': app.previous_school,
            'notes': app.notes,
            'status': app.status,
            'decision_note': app.decision_note,
            'submitted_at': app.submitted_at,
            'reviewed_at': app.reviewed_at,
            'student_profile_id': app.student_profile_id,
        } for app in qs]})

    def patch(self, request):
        app_id = request.query_params.get('id')
        if not app_id:
            return Response({'message': 'id is required.'}, status=400)
        app = AdmissionApplication.objects.filter(pk=app_id).first()
        if not app:
            return Response({'message': 'Application not found.'}, status=404)
        next_status = request.data.get('status', app.status)
        if next_status not in AdmissionApplication.ApplicationStatus.values:
            return Response({'message': 'Select a valid application status.'}, status=400)
        app.status = next_status
        app.decision_note = request.data.get('note', app.decision_note)
        app.reviewed_by = request.user
        app.reviewed_at = timezone.now()
        app.save()
        return Response({'message': 'Application updated.', 'status': app.status})


class ApplicationConvertView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def post(self, request, application_id):
        app = AdmissionApplication.objects.select_related('student_profile').filter(pk=application_id).first()
        if not app:
            return Response({'message': 'Application not found.'}, status=404)
        if app.student_profile_id:
            return Response({'message': 'This application has already been converted.'}, status=400)
        if app.status != AdmissionApplication.ApplicationStatus.REVIEWED:
            return Response({
                'message': 'Review the application before converting it.'
            }, status=400)

        grade = request.data.get('grade_level')
        stream = (request.data.get('stream') or '').strip()
        if grade not in GradeLevel.values or not stream:
            return Response({'message': 'A valid grade_level and stream are required.'}, status=400)
        if request.data.get('confirmed_duplicate') is not True:
            duplicate = StudentProfile.objects.filter(
                user__first_name__iexact=app.student_full_name.split()[0],
                user__last_name__iexact=app.student_full_name.split()[-1],
            ).exists()
            if duplicate:
                return Response({
                    'message': 'A likely duplicate exists.',
                    'errors': {'duplicate_confirmation_required': True},
                }, status=409)

        profile = SchoolProfile.load()
        year = timezone.now().year
        number = StudentProfile.objects.filter(admission_number__startswith=f'{profile.admission_prefix}/{year}/').count() + 1
        admission_number = f'{profile.admission_prefix}/{year}/{number:03d}'
        password = get_random_string(14)

        try:
            with transaction.atomic():
                parent = ParentProfile.objects.select_related('user').filter(
                    user__email__iexact=app.parent_email,
                ).first()
                if not parent:
                    parent = ParentProfile.objects.select_related('user').filter(
                        phone=app.parent_phone,
                    ).first()
                if not parent:
                    parent_username = app.parent_email.split('@')[0]
                    if User.objects.filter(username=parent_username).exists():
                        parent_username = f"{parent_username}-{year}-{number}"
                    parent_user = User.objects.create_user(
                        username=parent_username,
                        email=app.parent_email,
                        first_name=app.parent_full_name,
                        password=password,
                    )
                    parent = ParentProfile.objects.create(
                        user=parent_user,
                        phone=app.parent_phone,
                    )
                else:
                    parent.user.set_password(password)
                    parent.user.save(update_fields=['password'])
                parent_user = parent.user
                parts = app.student_full_name.strip().split()
                student_user = User.objects.create_user(
                    username=admission_number,
                    first_name=parts[0] if parts else app.student_full_name,
                    last_name=' '.join(parts[1:]),
                    password=password,
                )
                student_profile = StudentProfile.objects.create(
                    user=student_user,
                    admission_number=admission_number,
                    current_grade=grade,
                    stream=stream,
                    guardian_name=app.parent_full_name,
                    guardian_phone=app.parent_phone,
                )
                parent.children.add(student_profile)
                UserSecurity.objects.update_or_create(
                    user=parent_user,
                    defaults={'must_change_password': True},
                )
                UserSecurity.objects.update_or_create(
                    user=student_user,
                    defaults={'must_change_password': True},
                )
                app.status = 'accepted'
                app.reviewed_by = request.user
                app.reviewed_at = timezone.now()
                app.student_profile = student_profile
                app.save()
        except (IntegrityError, TypeError, ValueError) as exc:
            return Response({'message': 'Conversion failed.', 'errors': {'detail': str(exc)}}, status=400)

        return Response({
            'message': 'Application converted.',
            'application_id': app.id,
            'student_profile_id': app.student_profile_id,
            'credentials': [{
                'role': 'student',
                'identifier': admission_number,
                'password': password,
            }, {
                'role': 'parent',
                'identifier': app.parent_email,
                'password': password,
            }],
        })


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get('old_password', '')
        new_password = request.data.get('new_password', '')
        if not request.user.check_password(old_password):
            return Response({'message': 'The current password is incorrect.'}, status=400)
        try:
            validate_password(new_password, request.user)
        except ValidationError as exc:
            return Response({'message': 'Please choose a stronger password.', 'errors': {'new_password': exc.messages}}, status=400)
        request.user.set_password(new_password)
        request.user.save()
        security, _ = UserSecurity.objects.get_or_create(user=request.user)
        security.must_change_password = False
        security.save()
        return Response({'message': 'Password changed successfully.'})


class AdminDirectoryView(APIView):
    permission_classes = [IsAuthenticated, IsSchoolAdmin]

    def get(self, request):
        students = StudentProfile.objects.select_related('user').prefetch_related(
            'parents__user'
        ).order_by('admission_number')
        parents = ParentProfile.objects.select_related('user').prefetch_related(
            'children__user'
        ).order_by('user__last_name', 'user__first_name')
        staff = StaffProfile.objects.select_related('user').order_by('staff_number')
        class_assignments = ClassTeacherAssignment.objects.select_related(
            'teacher__user'
        ).order_by('-academic_year', 'grade_level', 'stream')
        subject_assignments = SubjectAssignment.objects.select_related(
            'teacher__user', 'learning_area'
        ).order_by('-academic_year', 'learning_area__grade_level', 'stream')
        learning_areas = LearningArea.objects.all().order_by(
            'grade_level', 'name'
        )

        return Response({
            'summary': {
                'students': students.count(),
                'parents': parents.count(),
                'staff': staff.count(),
                'classes': class_assignments.count(),
                'learning_areas': learning_areas.count(),
                'assessment_results': AssessmentResult.objects.count(),
                'published_terms': TermPublication.objects.filter(
                    is_published=True
                ).count(),
            },
            'students': [{
                'id': student.id,
                'name': student.user.get_full_name() or student.user.username,
                'username': student.user.username,
                'admission_number': student.admission_number,
                'upi_number': student.upi_number,
                'grade': student.current_grade,
                'grade_name': student.get_current_grade_display(),
                'stream': student.stream,
                'active': student.user.is_active,
                'parents': [
                    parent.user.get_full_name() or parent.user.username
                    for parent in student.parents.all()
                ],
            } for student in students],
            'parents': [{
                'id': parent.id,
                'name': parent.user.get_full_name() or parent.user.username,
                'username': parent.user.username,
                'phone': parent.phone,
                'active': parent.user.is_active,
                'children': [{
                    'id': child.id,
                    'name': child.user.get_full_name() or child.user.username,
                    'admission_number': child.admission_number,
                } for child in parent.children.all()],
            } for parent in parents],
            'staff': [{
                'id': member.id,
                'name': member.user.get_full_name() or member.user.username,
                'username': member.user.username,
                'staff_number': member.staff_number,
                'role': member.role,
                'phone': member.phone,
                'active': member.is_active,
            } for member in staff],
            'classes': [{
                'grade': assignment.grade_level,
                'grade_name': assignment.get_grade_level_display(),
                'stream': assignment.stream,
                'academic_year': assignment.academic_year,
                'teacher': (
                    assignment.teacher.user.get_full_name()
                    or assignment.teacher.user.username
                ),
            } for assignment in class_assignments],
            'learning_areas': [{
                'id': area.id,
                'name': area.name,
                'code': area.code,
                'grade': area.grade_level,
                'grade_name': area.get_grade_level_display(),
            } for area in learning_areas],
            'subject_assignments': [{
                'learning_area': assignment.learning_area.name,
                'learning_area_code': assignment.learning_area.code,
                'grade': assignment.learning_area.grade_level,
                'stream': assignment.stream,
                'academic_year': assignment.academic_year,
                'teacher': (
                    assignment.teacher.user.get_full_name()
                    or assignment.teacher.user.username
                ),
            } for assignment in subject_assignments],
            'academic_years': sorted({
                assignment.academic_year
                for assignment in class_assignments
            } | {
                assignment.academic_year
                for assignment in subject_assignments
            }),
            'terms': [{
                'value': value,
                'label': label,
            } for value, label in TermChoice.choices],
        })
