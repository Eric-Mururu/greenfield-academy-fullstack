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


from .models import StudentProfile, LearningArea, AssessmentResult, TermReport


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    email = serializers.EmailField(source='user.email', read_only=True)
    grade_display = serializers.CharField(source='get_current_grade_display', read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            'id',
            'full_name',
            'email',
            'admission_number',
            'upi_number',
            'current_grade',
            'grade_display',
            'stream',
            'guardian_name',
            'guardian_phone',
            'fee_balance',
        ]

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


class AssessmentResultSerializer(serializers.ModelSerializer):
    learning_area_name = serializers.CharField(source='learning_area.name', read_only=True)
    learning_area_code = serializers.CharField(source='learning_area.code', read_only=True)
    grade_display = serializers.CharField(source='get_grade_level_display', read_only=True)
    term_display = serializers.CharField(source='get_term_display', read_only=True)
    rubric_display = serializers.CharField(source='get_rubric_level_display', read_only=True)

    class Meta:
        model = AssessmentResult
        fields = [
            'id',
            'learning_area_name',
            'learning_area_code',
            'grade_level',
            'grade_display',
            'academic_year',
            'term',
            'term_display',
            'formative_score',
            'summative_score',
            'total_score',
            'rubric_level',
            'rubric_display',
            'facilitator_remark',
        ]


class TermReportSerializer(serializers.ModelSerializer):
    grade_display = serializers.CharField(source='get_grade_level_display', read_only=True)
    term_display = serializers.CharField(source='get_term_display', read_only=True)

    class Meta:
        model = TermReport
        fields = [
            'id',
            'grade_level',
            'grade_display',
            'academic_year',
            'term',
            'term_display',
            'days_present',
            'total_days',
            'core_competencies_notes',
            'co_curricular_notes',
            'class_teacher_remark',
            'headteacher_remark',
            'closing_date',
            'next_term_begins',
        ]