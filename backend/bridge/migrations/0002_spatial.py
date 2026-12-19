from django.db import migrations


def index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("CREATE EXTENSION IF NOT EXISTS postgis")
        schema_editor.execute(
            "CREATE INDEX IF NOT EXISTS donor_geo ON bridge_donor USING gist ((ST_Point(lon,lat,4326)::geography))"
        )


class Migration(migrations.Migration):
    dependencies = [("bridge", "0001_initial")]
    operations = [migrations.RunPython(index, migrations.RunPython.noop)]
