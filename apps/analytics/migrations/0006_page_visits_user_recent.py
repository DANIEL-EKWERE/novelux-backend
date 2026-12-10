# Index for "a person's latest visits" (master dashboard Users page).
# page_visits is large and written on every request, so on PostgreSQL the index
# is built CONCURRENTLY (no table lock; the site keeps logging visits).

from django.conf import settings
from django.db import migrations, models

INDEX = models.Index(fields=['user', '-created_at'], name='page_visits_user_recent')


def create_index(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('CREATE INDEX CONCURRENTLY IF NOT EXISTS page_visits_user_recent '
                              'ON page_visits (user_id, created_at DESC)')
    else:
        schema_editor.add_index(apps.get_model('analytics', 'PageVisit'), INDEX)


def drop_index(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('DROP INDEX CONCURRENTLY IF EXISTS page_visits_user_recent')
    else:
        schema_editor.remove_index(apps.get_model('analytics', 'PageVisit'), INDEX)


class Migration(migrations.Migration):
    atomic = False          # CREATE INDEX CONCURRENTLY can't run inside a transaction

    dependencies = [
        ('analytics', '0005_investor_returns'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[migrations.AddIndex(model_name='pagevisit', index=INDEX)],
            database_operations=[migrations.RunPython(create_index, drop_index)],
        ),
    ]
