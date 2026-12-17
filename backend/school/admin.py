
from django.contrib import admin

from .models import (
    NewsletterSubscriber,
    ContactMessage,
    AdmissionApplication,
    Program,
    Announcement,
    SchoolProfile,
    StudentProfile,
    LearningArea,
    AssessmentResult,
    TermReport,
    StaffProfile,
    ParentProfile,
    SubjectAssignment,
)

admin.site.site_header = ""
admin.site.site_title = "School Portal"
admin.site.index_title = "School Management"


@admin.register(SchoolProfile)
class SchoolProfileAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Identity', {'fields': ('name', 'short_name', 'motto', 'logo')}),
        ('Contact', {'fields': ('address', 'phone', 'email')}),
        ('Configuration', {'fields': (
            'primary_color', 'admission_prefix', 'current_academic_year',
            'current_term', 'term_closing_date', 'next_term_begins', 'sms_sender_id',
        )}),
    )

    def has_add_permission(self, request):
        return not SchoolProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'is_active', 'subscribed_at')
    list_filter = ('is_active',)
    search_fields = ('email',)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'full_name', 'email', 'is_resolved', 'created_at')
    list_filter = ('is_resolved',)
    search_fields = ('full_name', 'email', 'subject', 'message')


@admin.register(AdmissionApplication)
class AdmissionApplicationAdmin(admin.ModelAdmin):
    list_display = (
        'student_full_name',
        'grade_applying_for',
        'parent_full_name',
        'parent_phone',
        'status',
        'submitted_at',
    )
    list_filter = ('status', 'grade_applying_for')
    search_fields = (
        'student_full_name',
        'parent_full_name',
        'parent_email',
        'parent_phone',
    )


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('title', 'age_group', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('title', 'description', 'age_group')


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'event_date', 'is_published', 'published_at')
    list_editable = ('is_published',)
    list_filter = ('category', 'is_published')
    search_fields = ('title', 'summary')


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ('admission_number', 'user', 'current_grade', 'stream', 'upi_number', 'fee_balance')
    list_filter = ('current_grade', 'stream')
    search_fields = ('admission_number', 'upi_number', 'user__first_name', 'user__last_name', 'guardian_name')


@admin.register(LearningArea)
class LearningAreaAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'grade_level')
    list_filter = ('grade_level',)
    search_fields = ('code', 'name')


@admin.register(AssessmentResult)
class AssessmentResultAdmin(admin.ModelAdmin):
    list_display = (
        'student',
        'grade_level',
        'academic_year',
        'term',
        'learning_area',
        'formative_score',
        'summative_score',
        'total_score',
        'rubric_level',
    )
    list_filter = ('grade_level', 'academic_year', 'term', 'rubric_level')
    search_fields = ('student__admission_number', 'student__user__first_name', 'learning_area__name')
    readonly_fields = ('total_score', 'rubric_level')


@admin.register(TermReport)
class TermReportAdmin(admin.ModelAdmin):
    list_display = ('student', 'grade_level', 'academic_year', 'term', 'days_present', 'total_days')
    list_filter = ('grade_level', 'academic_year', 'term')
    search_fields = ('student__admission_number', 'student__user__first_name')


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('staff_number', 'user', 'role', 'phone', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = ('staff_number', 'user__first_name', 'user__last_name', 'user__username', 'phone')


@admin.register(ParentProfile)
class ParentProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'children_count')
    search_fields = ('user__first_name', 'user__last_name', 'user__username', 'phone')
    filter_horizontal = ('children',)

    @admin.display(description='Children')
    def children_count(self, obj):
        return obj.children.count()


@admin.register(SubjectAssignment)
class SubjectAssignmentAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'learning_area', 'stream', 'academic_year')
    list_filter = ('academic_year', 'stream', 'learning_area')
    search_fields = (
        'teacher__user__username',
        'teacher__user__first_name',
        'teacher__user__last_name',
        'learning_area__name',
    )
