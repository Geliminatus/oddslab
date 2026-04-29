import uuid
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sports', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Country',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=100, verbose_name='name')),
                ('code', models.CharField(max_length=3, unique=True, verbose_name='code')),
                ('flag_url', models.URLField(blank=True, verbose_name='flag URL')),
                ('is_active', models.BooleanField(default=True, verbose_name='active')),
            ],
            options={
                'verbose_name': 'country',
                'verbose_name_plural': 'countries',
                'ordering': ['name'],
                'db_table': 'countries',
            },
        ),
        migrations.AddField(
            model_name='sport',
            name='sport_type',
            field=models.CharField(
                blank=True, default='', max_length=20,
                choices=[
                    ('football', 'Football'), ('basketball', 'Basketball'),
                    ('tennis', 'Tennis'), ('hockey', 'Hockey'),
                ],
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='sport',
            name='icon',
            field=models.CharField(blank=True, default='', max_length=50),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='sport',
            name='priority',
            field=models.PositiveSmallIntegerField(default=50),
        ),
        migrations.CreateModel(
            name='League',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200, verbose_name='name')),
                ('slug', models.SlugField(unique=True)),
                ('logo_url', models.URLField(blank=True, verbose_name='logo URL')),
                ('is_active', models.BooleanField(default=True, verbose_name='active')),
                ('priority', models.PositiveSmallIntegerField(default=50)),
                ('country', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='leagues', to='sports.country', verbose_name='country',
                )),
                ('sport', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='leagues', to='sports.sport', verbose_name='sport',
                )),
            ],
            options={
                'verbose_name': 'league',
                'verbose_name_plural': 'leagues',
                'ordering': ['priority', 'name'],
                'db_table': 'leagues',
            },
        ),
        migrations.AddField(
            model_name='competition',
            name='league',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='competitions',
                to='sports.league',
                verbose_name='league',
            ),
        ),
        migrations.AlterField(
            model_name='userfavourite',
            name='target_type',
            field=models.CharField(
                choices=[('team', 'Team'), ('competition', 'Competition'), ('league', 'League')],
                max_length=15,
            ),
        ),
    ]
