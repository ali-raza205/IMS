# Dispatch details and receiving at the destination.
#
# Stock issued against a demand is dispatched with a vehicle, a driver or focal person and a contact, and travels
# "in transit": it leaves the giving storage location at once but reaches the demanding one only when that storage
# location records the receipt, with the quantity that actually arrived (less is a transit shortage).
# receipt_status: NULL for movements that need no receipt (everything before this, and other movements), which count
# in full at the destination as before; 'in_transit' counts nothing there yet; 'received' counts received_quantity.

from django.db import migrations

VIEW = '''
CREATE OR REPLACE VIEW stock_balance AS
SELECT row_number() OVER (ORDER BY storage_location_id, sto_shed_id, item_id, sub_cat_id, spec_id, status_id, condition_id, owner_id)
           AS row_id,
       storage_location_id, sto_shed_id, item_id, sub_cat_id, spec_id, status_id, condition_id, owner_id,
       sum(quantity) AS quantity
FROM (
    SELECT to_storage_location_id AS storage_location_id, to_sto_shed_id AS sto_shed_id,
           item_id, sub_cat_id, spec_id, status_id, condition_id, owner_id, {received} AS quantity
    FROM inventory_transaction WHERE to_storage_location_id IS NOT NULL AND approval_status = 'approved'
    UNION ALL
    SELECT from_storage_location_id, from_sto_shed_id, item_id, sub_cat_id, spec_id,
           coalesce(from_status_id, status_id), coalesce(from_condition_id, condition_id),
           coalesce(from_owner_id, owner_id), -quantity
    FROM inventory_transaction WHERE from_storage_location_id IS NOT NULL AND approval_status = 'approved'
) movement
GROUP BY storage_location_id, sto_shed_id, item_id, sub_cat_id, spec_id, status_id, condition_id, owner_id
HAVING sum(quantity) <> 0;
'''

RECEIVED = '''CASE receipt_status WHEN 'in_transit' THEN 0 WHEN 'received' THEN received_quantity ELSE quantity END'''

SQL = '''
ALTER TABLE inventory_transaction
    ADD COLUMN vehicle_no varchar(50),
    ADD COLUMN driver_name text,
    ADD COLUMN driver_contact varchar(50),
    ADD COLUMN dispatched_at timestamp with time zone,
    ADD COLUMN receipt_status varchar(10) CHECK (receipt_status IN ('in_transit', 'received')),
    ADD COLUMN received_quantity numeric(15, 2) CHECK (received_quantity >= 0),
    ADD COLUMN received_at timestamp with time zone,
    ADD COLUMN received_by bigint,
    ADD COLUMN collected_by text,
    ADD COLUMN receiving_remarks text,
    ADD COLUMN receiving_receipt varchar(255),
    ADD CONSTRAINT inventory_transaction_received_check CHECK (
        (receipt_status = 'received') = (received_quantity IS NOT NULL) AND received_quantity <= quantity);
CREATE INDEX inventory_transaction_receipt_status_idx ON inventory_transaction (receipt_status)
    WHERE receipt_status IS NOT NULL;
''' + VIEW.format(received=RECEIVED)

REVERSE_SQL = VIEW.format(received='quantity') + '''
DROP INDEX inventory_transaction_receipt_status_idx;
ALTER TABLE inventory_transaction
    DROP CONSTRAINT inventory_transaction_received_check,
    DROP COLUMN vehicle_no, DROP COLUMN driver_name, DROP COLUMN driver_contact, DROP COLUMN dispatched_at,
    DROP COLUMN receipt_status, DROP COLUMN received_quantity, DROP COLUMN received_at, DROP COLUMN received_by,
    DROP COLUMN collected_by, DROP COLUMN receiving_remarks, DROP COLUMN receiving_receipt;
'''


class Migration(migrations.Migration):

    dependencies = [
        ('db', '0017_demand_line_procurement'),
    ]

    operations = [
        migrations.RunSQL(SQL, REVERSE_SQL),
    ]
