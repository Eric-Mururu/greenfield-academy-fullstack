from django.db import migrations


def create_profile(apps, schema_editor):
    SchoolProfile = apps.get_model('school', 'SchoolProfile')
    SchoolProfile.objects.update_or_create(
        pk=1,
        defaults={
            'name': 'Greenfield Academy',
            'short_name': 'GREENFIELD',
            'motto': 'CBC & INTERNATIONAL SCHOOL',
            'address': '123 Education Lane, Knowledge City',
            'phone': '+254 700 123 456',
            'email': 'info@greenfieldacademy.ac.ke',
            'primary_color': '#0f2544',
            'admission_prefix': 'GFA',
            'current_academic_year': 2027,
            'current_term': 'TERM_1',
        },
    )


def remove_profile(apps, schema_editor):
    SchoolProfile = apps.get_model('school', 'SchoolProfile')
    SchoolProfile.objects.filter(pk=1).delete()


class Migration(migrations.Migration):
    dependencies = [('school', '0008_schoolprofile')]

    operations = [migrations.RunPython(create_profile, remove_profile)]
