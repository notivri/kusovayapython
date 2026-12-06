from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0002_alter_deliverytype_options_alter_order_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='currency',
            field=models.CharField(blank=True, help_text='Currency returned by Flask; filled automatically after Flask responds.', max_length=8, null=True),
        ),
    ]
