import uuid
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('sports', '0002_country_league'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Tip',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('market_type', models.CharField(max_length=30, verbose_name='market type')),
                ('prediction', models.CharField(max_length=200, verbose_name='prediction')),
                ('odds', models.DecimalField(decimal_places=3, max_digits=8, verbose_name='odds')),
                ('confidence', models.PositiveSmallIntegerField(
                    choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4'), (5, '5')],
                    default=3, verbose_name='confidence',
                )),
                ('tip_type', models.CharField(
                    choices=[('free', 'Free'), ('paid', 'Paid')],
                    default='free', max_length=10, verbose_name='tip type',
                )),
                ('price', models.DecimalField(decimal_places=2, default=0, max_digits=12, verbose_name='price')),
                ('analyst_name', models.CharField(blank=True, max_length=100, verbose_name='analyst')),
                ('reasoning', models.TextField(blank=True, verbose_name='reasoning')),
                ('status', models.CharField(
                    choices=[('pending', 'Pending'), ('won', 'Won'), ('lost', 'Lost'), ('void', 'Void')],
                    default='pending', max_length=10, verbose_name='status',
                )),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('match', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='tips', to='sports.match', verbose_name='match',
                )),
            ],
            options={'db_table': 'tips', 'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='TipBundle',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('paid_tips_count', models.PositiveIntegerField(default=0)),
                ('free_tips_earned', models.PositiveIntegerField(default=0)),
                ('free_tips_used', models.PositiveIntegerField(default=0)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='tip_bundle', to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={'db_table': 'tip_bundles'},
        ),
        migrations.CreateModel(
            name='TipPurchase',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('amount_paid', models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ('is_free_unlock', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('tip', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='purchases', to='tips.tip',
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='tip_purchases', to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'db_table': 'tip_purchases',
                'ordering': ['-created_at'],
                'unique_together': {('user', 'tip')},
            },
        ),
    ]
