from django.contrib.auth.models import User
from datetime import date
from django.test import TestCase
from rest_framework.test import APIClient, APITestCase

from .models import (
    AssessmentResult,
    GradeLevel,
    LearningArea,
    ParentProfile,
    SchoolProfile,
    StaffProfile,
    StaffRole,
    StudentProfile,
    SubjectAssignment,
    TermPublication,
    Payment,
    LedgerEntry,
    FeeStructure,
    FeeItem,
    Invoice,
    InvoiceLine,
    AdmissionApplication,
    UserSecurity,
    PasswordResetCode,
    TermReport,
    PaymentAllocation,
    InvoiceAdjustment,
)


class SchoolProfileTests(TestCase):
    def setUp(self):
        self.profile = SchoolProfile.load()

    def test_public_endpoint(self):
        response = APIClient().get('/api/school/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('name', response.data)
        self.assertNotIn('sms_sender_id', response.data)
        self.assertNotIn('term_closing_date', response.data)

    def test_singleton_load(self):
        self.assertEqual(SchoolProfile.load().pk, 1)
        profile = SchoolProfile.load()
        profile.name = 'New Name'
        profile.save()
        self.assertEqual(SchoolProfile.objects.count(), 1)
        SchoolProfile.load().save()
        self.assertEqual(SchoolProfile.objects.count(), 1)


class TeacherResultsTests(APITestCase):
    def setUp(self):
        self.profile = SchoolProfile.load()
        self.profile.current_academic_year = 2027
        self.profile.save()
        self.learning_area = LearningArea.objects.create(
            name='English', code='ENG', grade_level=GradeLevel.GRADE_7,
        )
        self.teacher_user = User.objects.create_user('teacher', password='Test@2027')
        self.teacher = StaffProfile.objects.create(
            user=self.teacher_user, role=StaffRole.TEACHER, staff_number='STF-T',
        )
        SubjectAssignment.objects.create(
            teacher=self.teacher,
            learning_area=self.learning_area,
            stream='East',
            academic_year=2027,
        )
        self.student_user = User.objects.create_user(
            'student', first_name='Demo', last_name='Learner', password='Test@2027',
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            admission_number='GFA/2027/001',
            current_grade=GradeLevel.GRADE_7,
            stream='East',
        )

    def test_assigned_teacher_can_read_save_and_update(self):
        self.client.force_authenticate(self.teacher_user)
        url = '/api/teacher/results/'
        params = {
            'learning_area': self.learning_area.id,
            'stream': 'East',
            'academic_year': 2027,
            'term': 'TERM_1',
        }
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, 200)
        payload = {
            **params,
            'results': [{
                'student_id': self.student.id,
                'formative_score': '70',
                'summative_score': '80',
                'facilitator_remark': 'Good progress',
            }],
        }
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['saved_count'], 1)
        payload['results'][0]['formative_score'] = '75'
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            AssessmentResult.objects.filter(
                student=self.student, learning_area=self.learning_area,
                academic_year=2027, term='TERM_1',
            ).count(),
            1,
        )
        self.assertEqual(
            AssessmentResult.objects.get(
                student=self.student, learning_area=self.learning_area,
            ).formative_score,
            75,
        )

    def test_permission_restrictions(self):
        other_user = User.objects.create_user('other', password='Test@2027')
        other = StaffProfile.objects.create(
            user=other_user, role=StaffRole.TEACHER, staff_number='STF-O',
        )
        users = [other_user]
        bursar_user = User.objects.create_user('bursar', password='Test@2027')
        StaffProfile.objects.create(
            user=bursar_user, role=StaffRole.BURSAR, staff_number='STF-B',
        )
        users.append(bursar_user)
        parent_user = User.objects.create_user('parent', password='Test@2027')
        ParentProfile.objects.create(user=parent_user, phone='+254700000001')
        users.extend([parent_user, self.student_user])

        params = {
            'learning_area': self.learning_area.id,
            'stream': 'East',
            'academic_year': 2027,
            'term': 'TERM_1',
        }
        for user in users:
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get('/api/teacher/results/', params).status_code, 403)
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/teacher/results/', params).status_code, 401)

    def test_admin_can_read_any_class(self):
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'Test@2027')
        self.client.force_authenticate(admin)
        response = self.client.get('/api/teacher/results/', {
            'learning_area': self.learning_area.id,
            'stream': 'East',
            'academic_year': 2027,
            'term': 'TERM_1',
        })
        self.assertEqual(response.status_code, 200)

    def test_validation_cases(self):
        self.client.force_authenticate(self.teacher_user)
        base = {
            'learning_area': self.learning_area.id,
            'stream': 'East',
            'academic_year': 2027,
            'term': 'TERM_1',
        }
        for results in (
            [],
            [{'student_id': self.student.id, 'formative_score': 120, 'summative_score': 70}],
            [{'student_id': self.student.id, 'formative_score': 70}],
            [{'student_id': 999999, 'formative_score': 70, 'summative_score': 70}],
        ):
            response = self.client.post(
                '/api/teacher/results/',
                {**base, 'results': results},
                format='json',
            )
            self.assertEqual(response.status_code, 400)


class VisibilityAndFeeTests(APITestCase):
    def setUp(self):
        self.student_user = User.objects.create_user('learner', password='Test@2027')
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            admission_number='GFA/2027/010',
            current_grade=GradeLevel.GRADE_7,
            stream='East',
        )
        parent_user = User.objects.create_user('parentA', password='Test@2027')
        self.parent = ParentProfile.objects.create(user=parent_user, phone='+254700000010')
        self.parent.children.add(self.student)
        structure = FeeStructure.objects.create(
            grade_level=GradeLevel.GRADE_7,
            academic_year=2027,
            term='TERM_1',
        )
        item = FeeItem.objects.create(
            structure=structure,
            name='Tuition',
            amount='500.00',
        )
        invoice = Invoice.objects.create(
            learner=self.student,
            academic_year=2027,
            term='TERM_1',
            number='INV-2027-001',
        )
        InvoiceLine.objects.create(
            invoice=invoice,
            fee_item=item,
            name=item.name,
            amount=item.amount,
        )

    def test_parent_cannot_read_unlinked_child(self):
        other_user = User.objects.create_user('learner2', password='Test@2027')
        other = StudentProfile.objects.create(
            user=other_user,
            admission_number='GFA/2027/011',
            current_grade=GradeLevel.GRADE_7,
            stream='East',
        )
        self.client.force_authenticate(self.parent.user)
        response = self.client.get(f'/api/parent/children/{other.id}/dashboard/')
        self.assertEqual(response.status_code, 404)

    def test_unpublished_dashboard_has_no_results(self):
        learning = LearningArea.objects.create(
            name='Mathematics', code='MAT', grade_level=GradeLevel.GRADE_7,
        )
        AssessmentResult.objects.create(
            student=self.student,
            learning_area=learning,
            grade_level=GradeLevel.GRADE_7,
            academic_year=2027,
            term='TERM_1',
            formative_score=70,
            summative_score=80,
        )
        self.client.force_authenticate(self.student_user)
        response = self.client.get('/api/portal/dashboard/?academic_year=2027&term=TERM_1&grade_level=GRADE_7')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['results'], [])

    def test_mpesacallback_replay_is_idempotent(self):
        payment = Payment.objects.create(
            learner=self.student,
            amount='500.00',
            method='mpesa_stk',
            status='pending',
            checkout_request_id='CHECKOUT-1',
        )
        payload = {
            'Body': {'stkCallback': {
                'CheckoutRequestID': 'CHECKOUT-1',
                'ResultCode': 0,
                'CallbackMetadata': {'Item': [
                    {'Name': 'Amount', 'Value': 500},
                    {'Name': 'MpesaReceiptNumber', 'Value': 'MPESA-1'},
                ]},
            }},
        }
        self.client.post('/api/mpesa/callback/', payload, format='json')
        self.client.post('/api/mpesa/callback/', payload, format='json')
        self.assertEqual(LedgerEntry.objects.filter(learner=self.student).count(), 1)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'confirmed')


class AdminDirectoryTests(APITestCase):
    def test_admin_directory_is_admin_only(self):
        admin = User.objects.create_superuser(
            'directory-admin',
            'directory-admin@example.com',
            'Test@2027',
        )
        self.client.force_authenticate(admin)
        response = self.client.get('/api/admin/directory/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('summary', response.data)
        self.assertIn('students', response.data)
        self.assertIn('parents', response.data)
        self.assertIn('staff', response.data)
        self.assertIn('classes', response.data)
        self.assertIn('learning_areas', response.data)

        teacher_user = User.objects.create_user(
            'directory-teacher',
            password='Test@2027',
        )
        StaffProfile.objects.create(
            user=teacher_user,
            role=StaffRole.TEACHER,
            staff_number='STF-DIR',
        )
        self.client.force_authenticate(teacher_user)
        response = self.client.get('/api/admin/directory/')
        self.assertEqual(response.status_code, 403)


class AdmissionsAndResetTests(APITestCase):
    def test_review_then_convert_existing_parent(self):
        admin = User.objects.create_superuser(
            'admission-admin',
            'admission-admin@example.com',
            'Test@2027',
        )
        parent_user = User.objects.create_user(
            'existing-parent',
            email='parent@example.com',
            password='OldPassword@2027',
        )
        parent = ParentProfile.objects.create(
            user=parent_user,
            phone='+254700000099',
        )
        application = AdmissionApplication.objects.create(
            student_full_name='New Learner',
            date_of_birth=date(2015, 1, 1),
            grade_applying_for=GradeLevel.GRADE_7,
            parent_full_name='Existing Parent',
            parent_email='parent@example.com',
            parent_phone='+254700000099',
        )
        self.client.force_authenticate(admin)
        response = self.client.patch(
            f'/api/admin/applications/?id={application.id}',
            {'status': 'reviewed', 'note': 'Reviewed'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            f'/api/admin/applications/{application.id}/convert/',
            {
                'grade_level': GradeLevel.GRADE_7,
                'stream': 'East',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        credentials = response.data['credentials']
        parent_password = next(
            item['password'] for item in credentials if item['role'] == 'parent'
        )
        parent_user.refresh_from_db()
        self.assertTrue(parent_user.check_password(parent_password))
        self.assertTrue(UserSecurity.objects.get(user=parent_user).must_change_password)
        self.assertEqual(ParentProfile.objects.get(pk=parent.pk).children.count(), 1)

        response = self.client.post(
            f'/api/admin/applications/{application.id}/convert/',
            {
                'grade_level': GradeLevel.GRADE_7,
                'stream': 'East',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_password_reset_request_and_confirm(self):
        user = User.objects.create_user(
            'reset-user',
            email='reset@example.com',
            password='OldPassword@2027',
        )
        response = self.client.post(
            '/api/auth/password-reset/request/',
            {'identifier': 'reset-user'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        reset = PasswordResetCode.objects.get(user=user, used=False)
        response = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'identifier': 'reset-user',
                'code': reset.code,
                'new_password': 'NewStrong@2027',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password('NewStrong@2027'))


class ClassReportingTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            'class-admin',
            'class-admin@example.com',
            'Test@2027',
        )
        self.teacher_user = User.objects.create_user(
            'class-teacher',
            password='Test@2027',
        )
        StaffProfile.objects.create(
            user=self.teacher_user,
            role=StaffRole.TEACHER,
            staff_number='STF-CLASS',
        )
        self.bursar_user = User.objects.create_user(
            'class-bursar',
            password='Test@2027',
        )
        StaffProfile.objects.create(
            user=self.bursar_user,
            role=StaffRole.BURSAR,
            staff_number='STF-FEE',
        )
        self.parent_user = User.objects.create_user(
            'class-parent',
            password='Test@2027',
        )
        ParentProfile.objects.create(
            user=self.parent_user,
            phone='+254700000777',
        )
        self.student_one = self._student(
            'class-student-one',
            'GFA/2027/101',
            'East',
        )
        self.student_two = self._student(
            'class-student-two',
            'GFA/2027/102',
            'East',
        )
        self.student_three = self._student(
            'class-student-three',
            'GFA/2027/103',
            'East',
        )
        self._student(
            'class-student-west',
            'GFA/2027/104',
            'West',
        )
        inactive_user = User.objects.create_user(
            'class-student-inactive',
            password='Test@2027',
            is_active=False,
        )
        StudentProfile.objects.create(
            user=inactive_user,
            admission_number='GFA/2027/105',
            current_grade=GradeLevel.GRADE_7,
            stream='East',
        )

    def _student(self, username, admission_number, stream):
        user = User.objects.create_user(
            username,
            first_name='Class',
            last_name=username.replace('-', ' ').title(),
            password='Test@2027',
        )
        return StudentProfile.objects.create(
            user=user,
            admission_number=admission_number,
            current_grade=GradeLevel.GRADE_7,
            stream=stream,
        )

    def test_class_list_filters_active_learners_and_permissions(self):
        params = {
            'academic_year': 2027,
            'grade_level': GradeLevel.GRADE_7,
            'stream': 'East',
        }
        self.client.force_authenticate(self.admin)
        response = self.client.get('/api/admin/class-lists/', params)
        self.assertEqual(response.status_code, 200)
        ids = [learner['id'] for learner in response.data['learners']]
        self.assertEqual(
            ids,
            [self.student_one.id, self.student_two.id, self.student_three.id],
        )
        self.assertEqual(len(ids), len(set(ids)))

        self.client.force_authenticate(self.teacher_user)
        self.assertEqual(
            self.client.get('/api/admin/class-lists/', params).status_code,
            200,
        )
        self.client.force_authenticate(self.bursar_user)
        self.assertEqual(
            self.client.get('/api/admin/class-lists/', params).status_code,
            200,
        )
        self.client.force_authenticate(self.parent_user)
        self.assertEqual(
            self.client.get('/api/admin/class-lists/', params).status_code,
            403,
        )
        self.client.force_authenticate(None)
        self.assertEqual(
            self.client.get('/api/admin/class-lists/', params).status_code,
            401,
        )

    def test_class_list_pdf(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get('/api/admin/class-lists/pdf/', {
            'academic_year': 2027,
            'grade_level': GradeLevel.GRADE_7,
            'stream': 'East',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_bulk_report_pdf_requires_published_results(self):
        learning_area = LearningArea.objects.create(
            name='English',
            code='CLASS-ENG',
            grade_level=GradeLevel.GRADE_7,
        )
        AssessmentResult.objects.create(
            student=self.student_one,
            learning_area=learning_area,
            grade_level=GradeLevel.GRADE_7,
            academic_year=2027,
            term='TERM_1',
            formative_score=70,
            summative_score=80,
        )
        TermReport.objects.create(
            student=self.student_one,
            grade_level=GradeLevel.GRADE_7,
            academic_year=2027,
            term='TERM_1',
            days_present=25,
            total_days=30,
            class_teacher_remark='Good progress',
        )
        params = {
            'academic_year': 2027,
            'grade_level': GradeLevel.GRADE_7,
            'stream': 'East',
            'term': 'TERM_1',
        }
        self.client.force_authenticate(self.admin)
        self.assertEqual(
            self.client.get('/api/admin/bulk-report-forms/', params).status_code,
            403,
        )

        TermPublication.objects.create(
            grade_level=GradeLevel.GRADE_7,
            stream='East',
            academic_year=2027,
            term='TERM_1',
            is_published=True,
        )
        response = self.client.get('/api/admin/bulk-report-forms/', params)
        self.assertEqual(response.status_code, 200)
        learner = next(
            item for item in response.data['learners']
            if item['id'] == self.student_one.id
        )
        self.assertEqual(learner['results'][0]['rubric_level'], 'ME')
        self.assertEqual(learner['term_report']['days_present'], 25)

        pdf_response = self.client.get(
            '/api/admin/bulk-report-forms/pdf/',
            params,
        )
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_response.content.startswith(b'%PDF'))

        self.client.force_authenticate(self.parent_user)
        self.assertEqual(
            self.client.get('/api/admin/bulk-report-forms/', params).status_code,
            403,
        )

    def test_class_fee_totals_adjustments_and_confirmed_allocations(self):
        structure = FeeStructure.objects.create(
            grade_level=GradeLevel.GRADE_7,
            academic_year=2027,
            term='TERM_1',
        )
        item = FeeItem.objects.create(
            structure=structure,
            name='Tuition',
            amount='500.00',
        )
        invoices = []
        lines = []
        for index, student in enumerate(
            [self.student_one, self.student_two, self.student_three],
            start=1,
        ):
            invoice = Invoice.objects.create(
                learner=student,
                academic_year=2027,
                term='TERM_1',
                number=f'CLASS-FEE-{index}',
            )
            line = InvoiceLine.objects.create(
                invoice=invoice,
                fee_item=item,
                name=item.name,
                amount=item.amount,
            )
            invoices.append(invoice)
            lines.append(line)

        InvoiceAdjustment.objects.create(
            invoice=invoices[0],
            adjustment_type=InvoiceAdjustment.AdjustmentType.CHARGE,
            description='Activity charge',
            reason='Approved charge',
            amount='100.00',
        )
        InvoiceAdjustment.objects.create(
            invoice=invoices[0],
            adjustment_type=InvoiceAdjustment.AdjustmentType.CREDIT,
            description='Scholarship credit',
            reason='Approved credit',
            amount='50.00',
        )

        fully_paid = Payment.objects.create(
            learner=self.student_one,
            amount='550.00',
            method='cash',
            status=Payment.Status.CONFIRMED,
        )
        PaymentAllocation.objects.create(
            payment=fully_paid,
            invoice_line=lines[0],
            amount='550.00',
        )
        partial = Payment.objects.create(
            learner=self.student_two,
            amount='300.00',
            method='cash',
            status=Payment.Status.CONFIRMED,
        )
        PaymentAllocation.objects.create(
            payment=partial,
            invoice_line=lines[1],
            amount='300.00',
        )
        for status, reference in (
            (Payment.Status.PENDING, 'PENDING'),
            (Payment.Status.FAILED, 'FAILED'),
        ):
            ignored = Payment.objects.create(
                learner=self.student_three,
                amount='500.00',
                method='cash',
                reference=reference,
                status=status,
            )
            PaymentAllocation.objects.create(
                payment=ignored,
                invoice_line=lines[2],
                amount='500.00',
            )

        params = {
            'academic_year': 2027,
            'grade_level': GradeLevel.GRADE_7,
            'stream': 'East',
            'term': 'TERM_1',
        }
        self.client.force_authenticate(self.bursar_user)
        response = self.client.get('/api/admin/class-fees/', params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['summary'], {
            'total_invoiced': '1550.00',
            'total_confirmed_payments': '850.00',
            'total_outstanding': '700.00',
            'fully_paid_count': 1,
            'partial_payment_count': 1,
            'unpaid_balance_count': 1,
        })
        first = next(
            item for item in response.data['learners']
            if item['id'] == self.student_one.id
        )
        self.assertEqual(first['total_invoiced'], '550.00')
        self.assertEqual(first['confirmed_paid'], '550.00')
        self.assertEqual(first['invoice_status'], 'paid')
        self.assertEqual(len(first['adjustments']), 2)

        pdf_response = self.client.get('/api/admin/class-fees/pdf/', params)
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_response.content.startswith(b'%PDF'))

        self.client.force_authenticate(self.teacher_user)
        self.assertEqual(
            self.client.get('/api/admin/class-fees/', params).status_code,
            403,
        )
