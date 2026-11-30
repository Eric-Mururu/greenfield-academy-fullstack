from rest_framework import serializers
from .models import NewsletterSubscriber, ContactMessage, AdmissionApplication, Program,Announcement


class NewsletterSubscriberSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ['id', 'email', 'subscribed_at', 'is_active']
        read_only_fields = ['id', 'subscribed_at', 'is_active']


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = [
            'id',
            'full_name',
            'email',
            'phone',
            'subject',
            'message',
            'created_at',
            'is_resolved',
        ]
        read_only_fields = ['id', 'created_at', 'is_resolved']


class AdmissionApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdmissionApplication
        fields = [
            'id',
            'student_full_name',
            'date_of_birth',
            'grade_applying_for',
            'previous_school',
            'parent_full_name',
            'parent_email',
            'parent_phone',
            'notes',
            'status',
            'submitted_at',
        ]
        read_only_fields = ['id', 'status', 'submitted_at']


class ProgramSerializer(serializers.ModelSerializer):
    class Meta:
        model = Program
        fields = [
            'id',
            'title',
            'description',
            'age_group',
            'image_url',
            'order',
        ]
class AnnouncementSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = Announcement
        fields = [
            'id',
            'title',
            'summary',
            'category',
            'category_display',
            'event_date',
            'published_at',
        ]