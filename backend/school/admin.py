from django.contrib import admin
from .models import NewsletterSubscriber, ContactMessage, AdmissionApplication

admin.site.site_header = ""  # Removes "Django administration" text
admin.site.site_title = "Greenfield Academy Portal"
admin.site.index_title = "Greenfield Academy — School Management"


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