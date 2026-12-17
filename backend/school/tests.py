from django.contrib.auth.models import User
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
