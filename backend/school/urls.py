from django.urls import path
from .auth_views import LoginView, LogoutView, MeView
from .views import SchoolProfileView
from .teacher_views import ResultsEntryView, TeacherAssignmentsView
from .report_views import ClassReportsView, HeadteacherRemarksView, PublishResultsView
from .report_views_extra import ParentChildrenView, ParentChildDashboardView, StudentReportPdfView
from .admin_api_views import ApplicationListView, ApplicationConvertView, ChangePasswordView
from .sms_views import SmsView
from .fee_views import (
    FeeStatementView,
    MpesaCallbackView,
    MpesaStkView,
    FeeStructureListCreateView,
    FeeStructureDetailView,
    FeeItemListCreateView,
    FeeItemDetailView,
    InvoiceGenerateView,
)
from .auth_views import PasswordResetRequestView, PasswordResetConfirmView
from django.http import JsonResponse
def health(request):
    return JsonResponse({'status': 'ok'})
from .views import (
    NewsletterSubscribeView,
    ContactMessageCreateView,
    AdmissionApplicationCreateView,
    ProgramListView,
    AnnouncementListView,
    StudentLoginView,
    StudentLogoutView,
    StudentDashboardView,
)

urlpatterns = [
    path('health/', health, name='health'),
    path('school/', SchoolProfileView.as_view(), name='school-profile'),
    path('teacher/assignments/', TeacherAssignmentsView.as_view(), name='teacher-assignments'),
    path('teacher/results/', ResultsEntryView.as_view(), name='teacher-results'),
    path('teacher/class-reports/', ClassReportsView.as_view(), name='teacher-class-reports'),
    path('admin/headteacher-remarks/', HeadteacherRemarksView.as_view(), name='admin-headteacher-remarks'),
    path('admin/publish-results/', PublishResultsView.as_view(), name='admin-publish-results'),
    path('parent/children/', ParentChildrenView.as_view(), name='parent-children'),
    path('parent/children/<int:student_id>/dashboard/', ParentChildDashboardView.as_view(), name='parent-child-dashboard'),
    path('reports/<int:student_id>/pdf/', StudentReportPdfView.as_view(), name='student-report-pdf'),
    path('admin/applications/', ApplicationListView.as_view(), name='admin-applications'),
    path('admin/applications/<int:application_id>/convert/', ApplicationConvertView.as_view(), name='admin-application-convert'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('auth/password-reset/request/', PasswordResetRequestView.as_view(), name='password-reset-request'),
    path('auth/password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
    path('admin/sms/', SmsView.as_view(), name='admin-sms'),
    path('fees/statement/', FeeStatementView.as_view(), name='fee-statement-self'),
    path('fees/statement/<int:student_id>/', FeeStatementView.as_view(), name='fee-statement'),
    path('fees/structures/', FeeStructureListCreateView.as_view(), name='fee-structures'),
    path('fees/structures/<int:structure_id>/', FeeStructureDetailView.as_view(), name='fee-structure-detail'),
    path('fees/structures/<int:structure_id>/items/', FeeItemListCreateView.as_view(), name='fee-items'),
    path('fees/items/<int:item_id>/', FeeItemDetailView.as_view(), name='fee-item-detail'),
    path('fees/invoices/generate/', InvoiceGenerateView.as_view(), name='invoice-generate'),
    path('mpesa/stk/', MpesaStkView.as_view(), name='mpesa-stk'),
    path('mpesa/callback/', MpesaCallbackView.as_view(), name='mpesa-callback'),
    path('newsletter/', NewsletterSubscribeView.as_view(), name='newsletter-subscribe'),
    path('contact/', ContactMessageCreateView.as_view(), name='contact-create'),
    path('applications/', AdmissionApplicationCreateView.as_view(), name='application-create'),
    path('programs/', ProgramListView.as_view(), name='program-list'),
    path('announcements/', AnnouncementListView.as_view(), name='announcement-list'),

    # CBC Student Portal
    path('portal/login/', StudentLoginView.as_view(), name='portal-login'),
    path('portal/logout/', StudentLogoutView.as_view(), name='portal-logout'),
    path('portal/dashboard/', StudentDashboardView.as_view(), name='portal-dashboard'),

    # Unified sign-in (staff, parents, students)
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
]
