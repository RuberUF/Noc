from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('club', '0008_entrenadorespagos_mes_pago')]

    operations = [
        migrations.AddField(
            model_name='entrenadorespagos',
            name='codigo_pago',
            field=models.CharField(blank=True, db_column='codigo_pago', max_length=30, null=True, unique=True),
        ),
    ]
