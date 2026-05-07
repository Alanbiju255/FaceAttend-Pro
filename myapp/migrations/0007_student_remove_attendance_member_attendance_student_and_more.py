from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0006_member_extra_data_systemsettings_custom_fields'),
    ]

    operations = [
        migrations.RenameModel(
            old_name='Member',
            new_name='Student',
        ),
        migrations.RenameField(
            model_name='student',
            old_name='emp_id',
            new_name='student_id',
        ),
        migrations.RenameField(
            model_name='attendance',
            old_name='member',
            new_name='student',
        ),
    ]
