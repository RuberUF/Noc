from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('club', '0007_periodos_costo_matricula_periodos_costo_mensualidad')]

    operations = [
        migrations.AddField(
            model_name='entrenadorespagos', name='mes_pago',
            field=models.DateField(blank=True, db_column='mes_pago', null=True),
        ),
        migrations.AddConstraint(
            model_name='entrenadorespagos',
            constraint=models.UniqueConstraint(fields=('fk_entrenadores', 'mes_pago'), name='unique_pago_entrenador_mes'),
        ),
    ]
