BEGIN;

ALTER TABLE manufacturing.batch
  ADD COLUMN IF NOT EXISTS planned_transfer_at TIMESTAMPTZ;

INSERT INTO manufacturing.property (
  object_type_id, api_name, name, data_type, required, is_title, is_primary_key, datasource_column
)
SELECT ot.id, 'plannedTransferAt', 'Planned Transfer', 'datetime', FALSE, FALSE, FALSE, 'planned_transfer_at'
FROM manufacturing.object_type AS ot
WHERE ot.api_name = 'batch'
  AND NOT EXISTS (
    SELECT 1 FROM manufacturing.property AS p
    WHERE p.object_type_id = ot.id AND p.api_name = 'plannedTransferAt'
  );

UPDATE manufacturing.property AS property
SET required = FALSE
FROM manufacturing.object_type AS object_type
WHERE object_type.id = property.object_type_id
  AND object_type.api_name = 'proposal'
  AND property.api_name = 'id';

INSERT INTO manufacturing.action_type (object_type_id, api_name, name, description, parameter_schema)
SELECT ot.id, action.api_name, action.name, action.description, action.parameter_schema::jsonb
FROM manufacturing.object_type AS ot
CROSS JOIN (VALUES
  ('placeOnHold', 'Place Batch on Hold',
   'Place a fermenting or conditioning batch on hold for a documented safety or contamination concern',
   '{"type":"object","properties":{"reason":{"type":"string","minLength":1}},"required":["reason"],"additionalProperties":false}'),
  ('extendRest', 'Extend Rest',
   'Push this batch''s planned transfer later by the specified number of days without changing other batches',
   '{"type":"object","properties":{"additionalDays":{"type":"number","exclusiveMinimum":0}},"required":["additionalDays"],"additionalProperties":false}'),
  ('scheduleEarlyTransfer', 'Schedule Early Transfer',
   'Move this batch''s planned transfer earlier when staying in current conditions is a risk; vessel availability is not validated',
   '{"type":"object","properties":{"plannedAt":{"type":"string","format":"date-time"}},"required":["plannedAt"],"additionalProperties":false}')
) AS action(api_name, name, description, parameter_schema)
WHERE ot.api_name = 'batch'
  AND NOT EXISTS (
    SELECT 1 FROM manufacturing.action_type AS existing
    WHERE existing.object_type_id = ot.id AND existing.api_name = action.api_name
  );

COMMIT;
