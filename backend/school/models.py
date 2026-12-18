from django.db import models
from django.conf import settings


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
    grade_applying_for = models.CharField(
        max_length=100,
        choices=[
            ('PP1', 'PP1'), ('PP2', 'PP2'),
            ('GRADE_1', 'Grade 1'), ('GRADE_2', 'Grade 2'),
            ('GRADE_3', 'Grade 3'), ('GRADE_4', 'Grade 4'),
            ('GRADE_5', 'Grade 5'), ('GRADE_6', 'Grade 6'),
            ('GRADE_7', 'Grade 7'), ('GRADE_8', 'Grade 8'),
            ('GRADE_9', 'Grade 9'),
        ],
    )
    previous_school = models.CharField(max_length=200, blank=True)

    parent_full_name = models.CharField(max_length=150)
    parent_email = models.EmailField()
    parent_phone = models.CharField(max_length=30)
    notes = models.TextField(blank=True)
    grade_applying_for_text = models.CharField(max_length=100, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='reviewed_admissions',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.TextField(blank=True)
    student_profile = models.OneToOneField(
        'StudentProfile', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='admission_application',
    )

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



class GradeLevel(models.TextChoices):
    PP1 = 'PP1', 'PP1'
    PP2 = 'PP2', 'PP2'
    GRADE_1 = 'GRADE_1', 'Grade 1'
    GRADE_2 = 'GRADE_2', 'Grade 2'
    GRADE_3 = 'GRADE_3', 'Grade 3'
    GRADE_4 = 'GRADE_4', 'Grade 4'
    GRADE_5 = 'GRADE_5', 'Grade 5'
    GRADE_6 = 'GRADE_6', 'Grade 6'
    GRADE_7 = 'GRADE_7', 'Grade 7'
    GRADE_8 = 'GRADE_8', 'Grade 8'
    GRADE_9 = 'GRADE_9', 'Grade 9'


class TermChoice(models.TextChoices):
    TERM_1 = 'TERM_1', 'Term 1'
    TERM_2 = 'TERM_2', 'Term 2'
    TERM_3 = 'TERM_3', 'Term 3'


class SchoolProfile(models.Model):
    name = models.CharField(max_length=200, default='Greenfield Academy')
    short_name = models.CharField(max_length=50, default='GREENFIELD')
    motto = models.CharField(max_length=255, blank=True)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    logo = models.ImageField(upload_to='school/', blank=True)
    primary_color = models.CharField(max_length=20, default='#0f2544')
    admission_prefix = models.CharField(max_length=20, default='GFA')
    current_academic_year = models.PositiveIntegerField(default=2027)
    current_term = models.CharField(max_length=10, choices=TermChoice.choices, default=TermChoice.TERM_1)
    term_closing_date = models.DateField(null=True, blank=True)
    next_term_begins = models.DateField(null=True, blank=True)
    sms_sender_id = models.CharField(max_length=11, blank=True)
    block_results_for_outstanding_fees = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'School profile'
        verbose_name_plural = 'School profile'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        return None

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class CBCRubric(models.TextChoices):
    EE = 'EE', 'Exceeding Expectations'
    ME = 'ME', 'Meeting Expectations'
    AE = 'AE', 'Approaching Expectations'
    BE = 'BE', 'Below Expectations'


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_profile',
    )
    admission_number = models.CharField(max_length=30, unique=True)
    upi_number = models.CharField(max_length=40, blank=True, help_text='NEMIS / KNEC Assessment Number')
    current_grade = models.CharField(max_length=15, choices=GradeLevel.choices, default=GradeLevel.GRADE_7)
    stream = models.CharField(max_length=30, default='East')
    guardian_name = models.CharField(max_length=150, blank=True)
    guardian_phone = models.CharField(max_length=30, blank=True)
    fee_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['admission_number']

    def __str__(self):
        full_name = self.user.get_full_name() or self.user.username
        return f"{self.admission_number} - {full_name} ({self.get_current_grade_display()})"


class LearningArea(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True)
    grade_level = models.CharField(max_length=15, choices=GradeLevel.choices)

    class Meta:
        ordering = ['grade_level', 'name']

    def __str__(self):
        return f"{self.get_grade_level_display()} - {self.name}"



class AssessmentResult(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='assessments')
    learning_area = models.ForeignKey(LearningArea, on_delete=models.CASCADE, related_name='assessments')
    grade_level = models.CharField(max_length=15, choices=GradeLevel.choices)
    academic_year = models.PositiveIntegerField()
    term = models.CharField(max_length=10, choices=TermChoice.choices)
    formative_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    summative_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total_score = models.DecimalField(max_digits=5, decimal_places=2, editable=False, default=0)
    rubric_level = models.CharField(max_length=2, choices=CBCRubric.choices, editable=False, default=CBCRubric.ME)
    facilitator_remark = models.TextField(blank=True)

    class Meta:
        ordering = ['academic_year', 'term', 'learning_area__name']
        unique_together = ('student', 'learning_area', 'academic_year', 'term')

    @staticmethod
    def compute_rubric(score: float) -> str:
        if score >= 80:
            return CBCRubric.EE
        if score >= 65:
            return CBCRubric.ME
        if score >= 50:
            return CBCRubric.AE
        return CBCRubric.BE

    def save(self, *args, **kwargs):
        self.total_score = round(
            (float(self.formative_score) + float(self.summative_score)) / 2,
            2,
        )
        self.rubric_level = self.compute_rubric(float(self.total_score))

        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            kwargs['update_fields'] = set(update_fields) | {
                'total_score',
                'rubric_level',
            }

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.admission_number} | {self.learning_area.name} ({self.get_term_display()} {self.academic_year})"


class TermReport(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name='term_reports')
    grade_level = models.CharField(max_length=15, choices=GradeLevel.choices)
    academic_year = models.PositiveIntegerField()
    term = models.CharField(max_length=10, choices=TermChoice.choices)
    days_present = models.PositiveIntegerField(default=0)
    total_days = models.PositiveIntegerField(default=0)
    core_competencies_notes = models.TextField(blank=True)
    co_curricular_notes = models.TextField(blank=True)
    class_teacher_remark = models.TextField(blank=True)
    headteacher_remark = models.TextField(blank=True)
    closing_date = models.DateField(null=True, blank=True)
    next_term_begins = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-academic_year', '-term']
        unique_together = ('student', 'grade_level', 'academic_year', 'term')

    def __str__(self):
        return f"{self.student.admission_number} - {self.get_grade_level_display()} {self.get_term_display()} {self.academic_year}"


class StaffRole(models.TextChoices):
    ADMIN = 'ADMIN', 'School Administrator'
    BURSAR = 'BURSAR', 'Bursar'
    TEACHER = 'TEACHER', 'Teacher'


class StaffProfile(models.Model):
    """A member of staff who can sign in: administrator, bursar or teacher."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='staff_profile',
    )
    role = models.CharField(max_length=10, choices=StaffRole.choices, default=StaffRole.TEACHER)
    staff_number = models.CharField(max_length=30, unique=True)
    phone = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['staff_number']

    def __str__(self):
        full_name = self.user.get_full_name() or self.user.username
        return f"{self.staff_number} - {full_name} ({self.get_role_display()})"


class ParentProfile(models.Model):
    """A parent or guardian who can sign in and see their children's fees and results."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='parent_profile',
    )
    phone = models.CharField(max_length=30)
    sms_opt_in = models.BooleanField(default=True)
    children = models.ManyToManyField(
        StudentProfile,
        related_name='parents',
        blank=True,
    )

    class Meta:
        ordering = ['user__last_name', 'user__first_name']

    def __str__(self):
        return self.user.get_full_name() or self.user.username



class ClassTeacherAssignment(models.Model):
    """Who is the class teacher of a class (grade + stream) in a given year.

    The class teacher writes the class teacher remark on term reports.
    """
    teacher = models.ForeignKey(
        StaffProfile,
        on_delete=models.CASCADE,
        related_name='class_assignments',
    )
    grade_level = models.CharField(max_length=15, choices=GradeLevel.choices)
    stream = models.CharField(max_length=30)
    academic_year = models.PositiveIntegerField()

    class Meta:
        ordering = ['-academic_year', 'grade_level', 'stream']
        unique_together = ('grade_level', 'stream', 'academic_year')

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.teacher_id and self.teacher.role not in (StaffRole.TEACHER, StaffRole.ADMIN):
            raise ValidationError({'teacher': 'Only teachers or administrators can be class teachers.'})

    def __str__(self):
        return f"{self.get_grade_level_display()} {self.stream} ({self.academic_year}): {self.teacher}"


class SubjectAssignment(models.Model):
    """Which teacher teaches a learning area to a stream in a given year.

    Subject teachers enter scores only for the learning areas assigned to them.
    """
    teacher = models.ForeignKey(
        StaffProfile,
        on_delete=models.CASCADE,
        related_name='subject_assignments',
    )
    learning_area = models.ForeignKey(
        LearningArea,
        on_delete=models.CASCADE,
        related_name='teacher_assignments',
    )
    stream = models.CharField(max_length=30)
    academic_year = models.PositiveIntegerField()

    class Meta:
        ordering = ['-academic_year', 'learning_area__grade_level', 'stream', 'learning_area__name']
        unique_together = ('learning_area', 'stream', 'academic_year')

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.teacher_id and self.teacher.role not in (StaffRole.TEACHER, StaffRole.ADMIN):
            raise ValidationError({'teacher': 'Only teachers or administrators can be assigned to teach a learning area.'})

    def __str__(self):
        return f"{self.learning_area} / {self.stream} ({self.academic_year}): {self.teacher}"


class TermPublication(models.Model):
    grade_level = models.CharField(max_length=15, choices=GradeLevel.choices)
    stream = models.CharField(max_length=30)
    academic_year = models.PositiveIntegerField()
    term = models.CharField(max_length=10, choices=TermChoice.choices)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='published_terms',
    )

    class Meta:
        unique_together = ('grade_level', 'stream', 'academic_year', 'term')


class UserSecurity(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='security',
    )
    must_change_password = models.BooleanField(default=False)


class SmsLog(models.Model):
    class Status(models.TextChoices):
        QUEUE = 'queued', 'Queued'
        SENT = 'sent', 'Sent'
        FAILED = 'failed', 'Failed'

    to = models.CharField(max_length=30)
    message = models.TextField()
    template = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUE)
    provider_message_id = models.CharField(max_length=200, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    learner = models.ForeignKey(
        StudentProfile, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='sms_logs',
    )
    parent = models.ForeignKey(
        ParentProfile, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='sms_logs',
    )



class FeeStructure(models.Model):
    grade_level = models.CharField(max_length=15, choices=GradeLevel.choices)
    academic_year = models.PositiveIntegerField()
    term = models.CharField(max_length=10, choices=TermChoice.choices)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-academic_year', 'grade_level', 'term']
        constraints = [
            models.UniqueConstraint(
                fields=['grade_level', 'academic_year', 'term'],
                name='unique_fee_structure_per_grade_year_term',
            ),
        ]

    def __str__(self):
        return f"{self.grade_level} - {self.academic_year} - {self.term}"


class FeeItem(models.Model):
    structure = models.ForeignKey(
        FeeStructure,
        on_delete=models.CASCADE,
        related_name='items',
    )
    name = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    optional = models.BooleanField(default=False)
    allocation_priority = models.PositiveIntegerField(
        default=100,
        help_text='Lower numbers are paid first during automatic allocation.',
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['allocation_priority', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['structure', 'name'],
                name='unique_fee_item_name_per_structure',
            ),
        ]

    def __str__(self):
        return f"{self.name} - {self.amount}"


class Invoice(models.Model):
    class Status(models.TextChoices):
        ISSUED = 'issued', 'Issued'
        PARTIALLY_PAID = 'partially_paid', 'Partially Paid'
        PAID = 'paid', 'Paid'
        CANCELLED = 'cancelled', 'Cancelled'

    learner = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name='invoices',
    )
    academic_year = models.PositiveIntegerField()
    term = models.CharField(max_length=10, choices=TermChoice.choices)
    number = models.CharField(max_length=40, unique=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ISSUED,
    )
    issued_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='created_invoices',
    )

    class Meta:
        ordering = ['-issued_at']
        constraints = [
            models.UniqueConstraint(
                fields=['learner', 'academic_year', 'term'],
                name='unique_invoice_per_learner_year_term',
            ),
        ]

    def __str__(self):
        return f"{self.number} - {self.learner.admission_number}"


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='lines',
    )
    fee_item = models.ForeignKey(
        FeeItem,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='invoice_lines',
    )
    name = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    allocation_priority = models.PositiveIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.name} - {self.amount}"


class InvoiceAdjustment(models.Model):
    class AdjustmentType(models.TextChoices):
        CHARGE = 'charge', 'Additional Charge'
        CREDIT = 'credit', 'Credit / Reduction'

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name='adjustments',
    )
    invoice_line = models.OneToOneField(
        InvoiceLine,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='adjustment',
    )
    adjustment_type = models.CharField(
        max_length=10,
        choices=AdjustmentType.choices,
    )
    description = models.CharField(max_length=200)
    reason = models.TextField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='invoice_adjustments',
    )

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.description} - {self.amount}"


class LedgerEntry(models.Model):
    learner = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name='ledger_entries',
    )
    date = models.DateTimeField(auto_now_add=True)
    kind = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='ledger_entries',
    )

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.kind} - {self.amount}"


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        FAILED = 'failed', 'Failed'

    learner = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name='payments',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20)
    reference = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    phone = models.CharField(max_length=30, blank=True)
    mpesa_receipt_number = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
    )
    checkout_request_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )
    transaction_date = models.DateTimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='recorded_payments',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.learner.admission_number} - {self.amount} - {self.status}"


class PaymentAllocation(models.Model):
    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name='allocations',
    )
    invoice_line = models.ForeignKey(
        InvoiceLine,
        on_delete=models.PROTECT,
        related_name='allocations',
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    allocated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['allocated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['payment', 'invoice_line'],
                name='unique_payment_allocation_per_invoice_line',
            ),
        ]

    def __str__(self):
        return f"{self.payment} -> {self.invoice_line} - {self.amount}"


class Receipt(models.Model):
    payment = models.OneToOneField(
        Payment,
        on_delete=models.PROTECT,
        related_name='receipt',
    )
    number = models.CharField(max_length=40, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.number


class MpesaTransaction(models.Model):
    checkout_request_id = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True,
    )
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.checkout_request_id or f"M-Pesa callback {self.pk}"


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='audit_logs',
    )
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=100, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PasswordResetCode(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reset_codes',
    )
    code = models.CharField(max_length=12)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
