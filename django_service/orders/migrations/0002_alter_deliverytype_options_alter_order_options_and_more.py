                                               

import django.core.validators
import django.db.models.deletion
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0001_initial'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='deliverytype',
            options={'ordering': ['name'], 'verbose_name': 'delivery type', 'verbose_name_plural': 'delivery types'},
        ),
        migrations.AlterModelOptions(
            name='order',
            options={'ordering': ['-created_at'], 'verbose_name': 'order', 'verbose_name_plural': 'orders'},
        ),
        migrations.AlterField(
            model_name='deliverytype',
            name='code',
            field=models.CharField(help_text='Machine code sent to Flask as `delivery_type`; must match a Flask tariff (e.g. foot / car / express).', max_length=32, unique=True),
        ),
        migrations.AlterField(
            model_name='deliverytype',
            name='name',
            field=models.CharField(help_text='Human-readable name.', max_length=100),
        ),
        migrations.AlterField(
            model_name='order',
            name='address',
            field=models.CharField(help_text='Delivery address.', max_length=255),
        ),
        migrations.AlterField(
            model_name='order',
            name='delivery_type',
            field=models.ForeignKey(help_text='Courier type; its `code` selects the Flask tariff.', on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='orders.deliverytype'),
        ),
        migrations.AlterField(
            model_name='order',
            name='distance_km',
            field=models.DecimalField(decimal_places=2, help_text='Distance in kilometres, >= 0. Sent to Flask.', max_digits=8, validators=[django.core.validators.MinValueValidator(Decimal('0'))]),
        ),
        migrations.AlterField(
            model_name='order',
            name='price',
            field=models.DecimalField(blank=True, decimal_places=2, help_text='Total cost; filled automatically after Flask responds.', max_digits=10, null=True),
        ),
        migrations.AlterField(
            model_name='order',
            name='status',
            field=models.CharField(choices=[('new', 'New'), ('calculated', 'Calculated'), ('error', 'Error')], default='new', help_text='Set automatically: new -> calculated | error.', max_length=16),
        ),
    ]
