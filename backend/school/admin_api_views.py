from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import get_random_string
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AdmissionApplication, GradeLevel, ParentProfile, SchoolProfile,
    StaffProfile, StudentProfile, UserSecurity,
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
            'status': app.status,
            'submitted_at': app.submitted_at,
            'student_profile_id': app.student_profile_id,
        } for app in qs]})

    def patch(self, request):
        app_id = request.query_params.get('id')
        if not app_id:
            return Response({'message': 'id is required.'}, status=400)
        app = AdmissionApplication.objects.filter(pk=app_id).first()
        if not app:
            return Response({'message': 'Application not found.'}, status=404)
        app.status = request.data.get('status', app.status)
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
        if app.status == 'accepted':
            return Response({'message': 'This application has already been accepted.'}, status=400)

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
                UserSecurity.objects.create(user=parent_user if 'parent_user' in locals() else parent.user, must_change_password=True)
                UserSecurity.objects.create(user=student_user, must_change_password=True)
                app.status = 'accepted'
                app.reviewed_by = request.user
                app.reviewed_at = timezone.now()
                app.student_profile = student_profile
                app.save()
        except Exception as exc:
            return Response({'message': 'Conversion failed.', 'errors': {'detail': str(exc)}}, status=400)

        return Response({
            'message': 'Application converted.',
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
