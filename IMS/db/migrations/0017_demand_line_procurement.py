# The DG PDMA can refer a demand line to new procurement when no warehouse has the stock and it is not requested
# from NDMA. The line stays pending, marked for procurement; the DG approves it from a warehouse once the procured
# stock has been received there.

from django.db import migrations

SQL = '''
ALTER TABLE demand_line ADD COLUMN for_procurement boolean NOT NULL DEFAULT false;
'''

REVERSE_SQL = '''
ALTER TABLE demand_line DROP COLUMN for_procurement;
'''


class Migration(migrations.Migration):

    dependencies = [
        ('db', '0016_item_condition_shelf_life'),
    ]

    operations = [
        migrations.RunSQL(SQL, REVERSE_SQL),
    ]
