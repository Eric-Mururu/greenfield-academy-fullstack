from django.db import migrations, models


def map_grades(apps, schema_editor):
    Application = apps.get_model('school', 'AdmissionApplication')
    mapping = {
        'pp1': 'PP1',
        'pp2': 'PP2',
        'grade 1': 'GRADE_1',
        'grade 2': 'GRADE_2',
        'grade 3': 'GRADE_3',
        'grade 4': 'GRADE_4',
        'grade 5': 'GRADE_5',
        'grade 6': 'GRADE_6',
        'grade 7': 'GRADE_7',
        'grade 8': 'GRADE_8',
        'grade 9': 'GRADE_9',
    }
    for app in Application.objects.all():
        raw = (app.grade_applying_for or '').strip().lower()
        mapped = mapping.get(raw)
        if mapped:
            app.grade_applying_for = mapped
        else:
            app.grade_applying_for_text = app.grade_applying_for
            app.grade_applying_for = 'GRADE_7'
        app.save(update_fields=['grade_applying_for', 'grade_applying_for_text'])


def reverse_grades(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [('school', '0011_feestructure_mpesatransaction_and_more')]

    operations = [
        migrations.RunPython(map_grades, reverse_grades),
        migrations.AlterField(
            model_name='admissionapplication',
            name='grade_applying_for',
            field=models.CharField(
                choices=[
                    ('PP1', 'PP1'), ('PP2', 'PP2'),
                    ('GRADE_1', 'Grade 1'), ('GRADE_2', 'Grade 2'),
                    ('GRADE_3', 'Grade 3'), ('GRADE_4', 'Grade 4'),
                    ('GRADE_5', 'Grade 5'), ('GRADE_6', 'Grade 6'),
                    ('GRADE_7', 'Grade 7'), ('GRADE_8', 'Grade 8'),
                    ('GRADE_9', 'Grade 9'),
                ],
                max_length=100,
            ),
        ),
    ]
