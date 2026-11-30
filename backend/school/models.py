from django.db import models


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-subscribed_at']

    def __str__(self):
        return self.email


class ContactMessage(models.Model):
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.subject} - {self.full_name}"
    

class AdmissionApplication(models.Model):
    class ApplicationStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        REVIEWED = 'reviewed', 'Reviewed'
        ACCEPTED = 'accepted', 'Accepted'
        REJECTED = 'rejected', 'Rejected'

    student_full_name = models.CharField(max_length=150)
    date_of_birth = models.DateField()
    grade_applying_for = models.CharField(max_length=100)
    previous_school = models.CharField(max_length=200, blank=True)

    parent_full_name = models.CharField(max_length=150)
    parent_email = models.EmailField()
    parent_phone = models.CharField(max_length=30)
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=ApplicationStatus.choices,
        default=ApplicationStatus.PENDING,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.student_full_name} - {self.grade_applying_for} ({self.get_status_display()})"


class Program(models.Model):
    title = models.CharField(max_length=120)
    description = models.TextField()
    age_group = models.CharField(max_length=80)
    image_url = models.URLField(max_length=500)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.title


class Announcement(models.Model):
    class Category(models.TextChoices):
        NEWS = 'news', 'News'
        EVENT = 'event', 'Event'

    title = models.CharField(max_length=160)
    summary = models.TextField()
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.NEWS,
    )
    event_date = models.DateField(null=True, blank=True)
    is_published = models.BooleanField(default=True)
    published_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-published_at']

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title}"    