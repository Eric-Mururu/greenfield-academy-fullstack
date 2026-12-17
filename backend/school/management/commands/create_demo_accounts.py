from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from school.models import (
    ClassTeacherAssignment,
    LearningArea,
    ParentProfile,
    StaffProfile,
    StaffRole,
    StudentProfile,
    SubjectAssignment,
)

DEMO_PASSWORD = 'Demo@2027'


class Command(BaseCommand):
    help = 'Create demo bursar, teacher and parent accounts for testing (development only).'

    def add_arguments(self, parser):
        parser.add_argument('--year', type=int, default=2027, help='Academic year for the teacher assignments.')

    def _user(self, username, first_name, last_name, email):
        user, _ = User.objects.get_or_create(
            username=username,
            defaults={'first_name': first_name, 'last_name': last_name, 'email': email},
        )
        user.set_password(DEMO_PASSWORD)
        user.save()
        return user

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Demo accounts can only be created when DEBUG=True (never on the live server).')

        year = options['year']

        bursar_user = self._user('bursar.demo', 'Grace', 'Wanjiru', 'bursar.demo@example.com')
        StaffProfile.objects.update_or_create(
            user=bursar_user,
            defaults={'role': StaffRole.BURSAR, 'staff_number': 'STF-001', 'phone': '0700000001', 'is_active': True},
        )

        teacher_user = self._user('teacher.demo', 'Peter', 'Otieno', 'teacher.demo@example.com')
        teacher, _ = StaffProfile.objects.update_or_create(
            user=teacher_user,
            defaults={'role': StaffRole.TEACHER, 'staff_number': 'STF-002', 'phone': '0700000002', 'is_active': True},
        )

        student = StudentProfile.objects.order_by('id').first()
        if student:
            ClassTeacherAssignment.objects.update_or_create(
                grade_level=student.current_grade,
                stream=student.stream,
                academic_year=year,
                defaults={'teacher': teacher},
            )
            for area in LearningArea.objects.filter(grade_level=student.current_grade)[:3]:
                SubjectAssignment.objects.update_or_create(
                    learning_area=area,
                    stream=student.stream,
                    academic_year=year,
                    defaults={'teacher': teacher},
                )

        parent_user = self._user('parent.demo', 'Mary', 'Kamau', 'parent.demo@example.com')
        parent, _ = ParentProfile.objects.update_or_create(user=parent_user, defaults={'phone': '0700000003'})
        if student:
            parent.children.add(student)

        self.stdout.write(self.style.SUCCESS('Demo accounts are ready (password for all: %s):' % DEMO_PASSWORD))
        self.stdout.write('  Bursar   sign in with: STF-001   (or bursar.demo)')
        self.stdout.write('  Teacher  sign in with: STF-002   (or teacher.demo)')
        self.stdout.write('  Parent   sign in with: parent.demo')
        if student:
            self.stdout.write('  Teacher is class teacher of %s %s for %s and teaches 3 learning areas there.' % (
                student.get_current_grade_display(), student.stream, year))
