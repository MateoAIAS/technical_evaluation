from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("trenes", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="tren",
            name="en_pie_cohorte",
            field=models.PositiveIntegerField(
                default=0,
                help_text="Racimos en pie de la cohorte justo después de este tren.",
            ),
            preserve_default=False,
        ),
    ]