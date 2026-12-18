from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.conf import settings
from django.core.mail import send_mail
from smtplib import SMTPException
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import ParentProfile, StaffProfile, StudentProfile, AuditLog, PasswordResetCode, UserSecurity
from .permissions import PARENT, STAFF_ROLES, STUDENT, get_role




def _find_user(identifier):
    """Find a user by admission number, staff number, username or email."""
    student = StudentProfile.objects.select_related('user').filter(
        admission_number__iexact=identifier
    ).first()
    if student:
        return student.user

    staff = StaffProfile.objects.select_related('user').filter(
        staff_number__iexact=identifier
    ).first()
    if staff:
        return staff.user

    return (
        User.objects.filter(username__iexact=identifier).first()
        or User.objects.filter(email__iexact=identifier).first()
    )


def _user_payload(user, role):
    """Describe the signed-in user and what they can see, based on their role."""
    payload = {
        'id': user.id,
        'full_name': user.get_full_name() or user.username,
        'email': user.email,
        'role': role,
    }
    security = getattr(user, 'security', None)
    payload['must_change_password'] = bool(security and security.must_change_password)

    if role in STAFF_ROLES:
        staff = getattr(user, 'staff_profile', None)
        payload['staff_number'] = staff.staff_number if staff else ''
    elif role == PARENT:
        parent = ParentProfile.objects.get(user=user)
        payload['children'] = [
            {
                'id': child.id,
                'full_name': child.user.get_full_name() or child.user.username,
                'admission_number': child.admission_number,
                'grade_display': child.get_current_grade_display(),
                'stream': child.stream,
            }
            for child in parent.children.select_related('user')
        ]
    elif role == STUDENT:
        student = user.student_profile
        payload['admission_number'] = student.admission_number
        payload['grade_display'] = student.get_current_grade_display()
        payload['stream'] = student.stream

    return payload


class LoginView(APIView):
    """One sign-in for administrators, bursars, teachers, parents and students."""
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        identifier = (request.data.get('identifier') or '').strip()
        password = request.data.get('password') or ''

        if not identifier or not password:
            return Response(
                {'message': 'Please enter your username or ID number and your password.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invalid = Response(
            {'message': 'Invalid ID number or password.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

        matched = _find_user(identifier)
        if matched is None:
            AuditLog.objects.create(action='login_failed', details={'identifier': identifier[:30]})
            return invalid

        user = authenticate(username=matched.username, password=password)
        if user is None:
            AuditLog.objects.create(action='login_failed', details={'identifier': identifier[:30]})
            return invalid

        role = get_role(user)
        if role is None:
            return invalid

        token, _ = Token.objects.get_or_create(user=user)
        AuditLog.objects.create(actor=user, action='login_success')
        return Response(
            {
                'message': 'Login successful.',
                'token': token.key,
                'user': _user_payload(user, role),
            },
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    """Who am I? Used by the frontend to restore a session."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_role(request.user)
        if role is None:
            return Response(
                {'message': 'This account has no role.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({'user': _user_payload(request.user, role)}, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password_reset'

    def post(self, request):
        identifier = (request.data.get('identifier') or '').strip()
        user = _find_user(identifier)
        if user:
            code = ''.join(str(__import__('random').SystemRandom().randint(0, 9)) for _ in range(6))
            PasswordResetCode.objects.filter(user=user, used=False).update(used=True)
            PasswordResetCode.objects.create(
                user=user,
                code=code,
                expires_at=timezone.now() + timedelta(minutes=10),
            )
            if user.email:
                try:
                    send_mail(
                        'Password reset code',
                        f'Your password reset code is {code}. It expires in 10 minutes.',
                        settings.DEFAULT_FROM_EMAIL,
                        [user.email],
                        fail_silently=False,
                    )
                except (SMTPException, OSError):
                    pass
        return Response({'message': 'If the account exists, a reset code has been sent.'})


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password_reset'

    def post(self, request):
        identifier = (request.data.get('identifier') or '').strip()
        code = (request.data.get('code') or '').strip()
        new_password = request.data.get('new_password') or ''
        user = _find_user(identifier)
        reset = PasswordResetCode.objects.filter(
            user=user,
            code=code,
            used=False,
            expires_at__gt=timezone.now(),
        ).first() if user else None
        if not reset:
            return Response({'message': 'Invalid or expired reset code.'}, status=400)
        try:
            validate_password(new_password, user)
        except ValidationError as exc:
            return Response({'message': 'Please choose a stronger password.', 'errors': {'new_password': exc.messages}}, status=400)
        user.set_password(new_password)
        user.save()
        reset.used = True
        reset.save()
        security, _ = UserSecurity.objects.get_or_create(user=user)
        security.must_change_password = False
        security.save()
        return Response({'message': 'Password reset successfully.'})
