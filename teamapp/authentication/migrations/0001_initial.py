
from django.db import migrations, models


def create_admin_group(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Group = apps.get_model('auth', 'Group')

    # get or create the group
    group, created = Group.objects.get_or_create(name='admin')
    group_admin_store, created = Group.objects.get_or_create(name='admin_store')
    group_admin_restaurant, created = Group.objects.get_or_create(name='admin_restaurant')
    group_colaborator, created = Group.objects.get_or_create(name='colaborator')



class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.RunPython(create_admin_group, reverse_code=migrations.RunPython.noop)
    ]
