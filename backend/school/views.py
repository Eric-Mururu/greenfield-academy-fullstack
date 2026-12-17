from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from .models import NewsletterSubscriber, ContactMessage, AdmissionApplication, Program, Announcement, SchoolProfile
from .serializers import (
    NewsletterSubscriberSerializer,
    ContactMessageSerializer,
    AdmissionApplicationSerializer,
    ProgramSerializer,
    AnnouncementSerializer,
)


class SchoolProfileView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        profile = SchoolProfile.load()
        logo_url = request.build_absolute_uri(profile.logo.url) if profile.logo else None
        return Response({
            'name': profile.name,
            'short_name': profile.short_name,
            'motto': profile.motto,
            'address': profile.address,
            'phone': profile.phone,
            'email': profile.email,
            'logo_url': logo_url,
            'primary_color': profile.primary_color,
            'current_academic_year': profile.current_academic_year,
            'current_term': profile.current_term,
        })


class NewsletterSubscribeView(APIView):
    def post(self, request):
        serializer = NewsletterSubscriberSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Subscribed to the Greenfield Academy newsletter.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "message": "Could not subscribe.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ContactMessageCreateView(APIView):
    def post(self, request):
        serializer = ContactMessageSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Your message has been received.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "message": "Please check the form fields.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class AdmissionApplicationCreateView(APIView):
    def post(self, request):
        serializer = AdmissionApplicationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    "message": "Admission application submitted successfully.",
                    "data": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(
            {
                "message": "Please check the application fields.",
                "errors": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


class ProgramListView(APIView):
    def get(self, request):
        programs = Program.objects.filter(is_active=True)
        serializer = ProgramSerializer(programs, many=True)
        return Response(
            {
                "message": "Programs retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
class AnnouncementListView(APIView):
    def get(self, request):
        announcements = Announcement.objects.filter(is_published=True)
        serializer = AnnouncementSerializer(announcements, many=True)
        return Response(
            {
                "message": "Announcements retrieved successfully.",
                "data": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db.models import Avg
from rest_framework.authtoken.models import Token
from rest_framework.permissions import IsAuthenticated
from .permissions import get_role

from .models import StudentProfile, AssessmentResult, TermReport, TermPublication
from .serializers import (
    StudentProfileSerializer,
    AssessmentResultSerializer,
    TermReportSerializer,
)


class StudentLoginView(APIView):
    def post(self, request):
        identifier = (request.data.get('identifier') or '').strip()
        password = request.data.get('password') or ''

        if not identifier or not password:
            return Response(
                {'message': 'Please enter your admission number/username and password.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = None
        # 1. Match by Admission Number (case-insensitive)
        profile = StudentProfile.objects.select_related('user').filter(
            admission_number__iexact=identifier
        ).first()
        if profile:
            user = authenticate(username=profile.user.username, password=password)

        # 2. Fallback to username or email
        if user is None:
            matched_user = (
                User.objects.filter(username__iexact=identifier).first()
                or User.objects.filter(email__iexact=identifier).first()
            )
            if matched_user:
                user = authenticate(username=matched_user.username, password=password)

        if user is None or not hasattr(user, 'student_profile'):
            return Response(
                {'message': 'Invalid admission number or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                'message': 'Login successful.',
                'token': token.key,
                'student': StudentProfileSerializer(user.student_profile).data,
            },
            status=status.HTTP_200_OK,
        )


class StudentLogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)


class StudentDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, 'student_profile', None)
        if not profile:
            return Response(
                {'message': 'No student profile linked to this account.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        from .services.dashboard import build_dashboard
        return Response(
            build_dashboard(
                profile,
                request.query_params,
                published_only=get_role(request.user) in ('STUDENT', 'PARENT'),
            ),
            status=status.HTTP_200_OK,
        )

        assessments = AssessmentResult.objects.filter(student=profile).select_related('learning_area')
        role = get_role(request.user)
        if role in ('STUDENT', 'PARENT'):
            published = TermPublication.objects.filter(
                is_published=True,
                grade_level=profile.current_grade,
                stream__iexact=profile.stream,
            ).values_list('academic_year', 'term')
            if published:
                assessments = assessments.filter(
                    term__in=[term for _, term in published],
                    academic_year__in=[year for year, _ in published],
                )
        reports = TermReport.objects.filter(student=profile)

        # Determine available (grade_level, academic_year, term) periods
        periods_qs = (
            assessments.values('grade_level', 'academic_year', 'term')
            .distinct()
            .order_by('-academic_year', '-term')
        )
        available_periods = []
        for p in periods_qs:
            sample = assessments.filter(
                grade_level=p['grade_level'],
                academic_year=p['academic_year'],
                term=p['term'],
            ).first()
            available_periods.append({
                'grade_level': p['grade_level'],
                'grade_display': sample.get_grade_level_display() if sample else p['grade_level'],
                'academic_year': p['academic_year'],
                'term': p['term'],
                'term_display': sample.get_term_display() if sample else p['term'],
            })

        # Filter requested period or default to latest
        req_grade = request.query_params.get('grade_level')
        req_year = request.query_params.get('academic_year')
        req_term = request.query_params.get('term')

        if not (req_grade and req_year and req_term) and available_periods:
            latest = available_periods[0]
            req_grade = latest['grade_level']
            req_year = latest['academic_year']
            req_term = latest['term']

        filtered_results = assessments.none()
        term_report = None
        if req_grade and req_year and req_term:
            filtered_results = assessments.filter(
                grade_level=req_grade,
                academic_year=req_year,
                term=req_term,
            )
            term_report = reports.filter(
                grade_level=req_grade,
                academic_year=req_year,
                term=req_term,
            ).first()

        rubric_counts = {'EE': 0, 'ME': 0, 'AE': 0, 'BE': 0}
        for r in filtered_results:
            if r.rubric_level in rubric_counts:
                rubric_counts[r.rubric_level] += 1

        # Longitudinal progression across all recorded grades/terms (chronological)
        progression = []
        chronological_periods = (
            assessments.values('grade_level', 'academic_year', 'term')
            .distinct()
            .order_by('academic_year', 'term')
        )
        for p in chronological_periods:
            period_items = assessments.filter(
                grade_level=p['grade_level'],
                academic_year=p['academic_year'],
                term=p['term'],
            )
            avg_score = period_items.aggregate(avg=Avg('total_score'))['avg'] or 0
            sample = period_items.first()
            progression.append({
                'grade_level': p['grade_level'],
                'grade_display': sample.get_grade_level_display() if sample else p['grade_level'],
                'academic_year': p['academic_year'],
                'term': p['term'],
                'term_display': sample.get_term_display() if sample else p['term'],
                'average_score': round(float(avg_score), 1),
                'overall_rubric': AssessmentResult.compute_rubric(float(avg_score)),
                'ee_count': period_items.filter(rubric_level='EE').count(),
                'me_count': period_items.filter(rubric_level='ME').count(),
                'ae_count': period_items.filter(rubric_level='AE').count(),
                'be_count': period_items.filter(rubric_level='BE').count(),
            })

        return Response(
            {
                'student': StudentProfileSerializer(profile).data,
                'selected_period': {
                    'grade_level': req_grade,
                    'academic_year': int(req_year) if req_year else None,
                    'term': req_term,
                },
                'available_periods': available_periods,
                'rubric_summary': rubric_counts,
                'results': AssessmentResultSerializer(filtered_results, many=True).data,
                'term_report': TermReportSerializer(term_report).data if term_report else None,
                'progression': progression,
            },
            status=status.HTTP_200_OK,
        )