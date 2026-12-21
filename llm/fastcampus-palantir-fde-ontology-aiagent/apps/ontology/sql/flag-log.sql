BEGIN;

CREATE TABLE IF NOT EXISTS manufacturing.flag_log (
  id TEXT PRIMARY KEY,
  batch_id TEXT NOT NULL REFERENCES manufacturing.batch(id),
  reason TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high')),
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved', 'dismissed')),
  flagged_by TEXT NOT NULL,
  flagged_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  resolved_at TIMESTAMPTZ
);

INSERT INTO manufacturing.object_type (api_name, name, description, "schema", datasource_table)
VALUES ('flagLog', 'Flag Log', 'Operational flags raised against production batches', 'manufacturing', 'flag_log')
ON CONFLICT (api_name) DO UPDATE SET
  name = EXCLUDED.name,
  description = EXCLUDED.description,
  "schema" = EXCLUDED."schema",
  datasource_table = EXCLUDED.datasource_table;

INSERT INTO manufacturing.property (
  object_type_id, api_name, name, data_type, required, is_title, is_primary_key, datasource_column
)
SELECT ot.id, p.api_name, p.name, p.data_type, p.required, p.is_title, p.is_primary_key, p.datasource_column
FROM (VALUES
  ('id', 'ID', 'string', TRUE, TRUE, TRUE, 'id'),
  ('batchId', 'Batch', 'string', TRUE, FALSE, FALSE, 'batch_id'),
  ('reason', 'Reason', 'string', TRUE, FALSE, FALSE, 'reason'),
  ('severity', 'Severity', 'enum', TRUE, FALSE, FALSE, 'severity'),
  ('status', 'Status', 'enum', TRUE, FALSE, FALSE, 'status'),
  ('flaggedBy', 'Flagged By', 'string', TRUE, FALSE, FALSE, 'flagged_by'),
  ('flaggedAt', 'Flagged At', 'datetime', TRUE, FALSE, FALSE, 'flagged_at'),
  ('resolvedAt', 'Resolved At', 'datetime', FALSE, FALSE, FALSE, 'resolved_at')
) AS p(api_name, name, data_type, required, is_title, is_primary_key, datasource_column)
JOIN manufacturing.object_type AS ot ON ot.api_name = 'flagLog'
ON CONFLICT (object_type_id, api_name) DO UPDATE SET
  name = EXCLUDED.name,
  data_type = EXCLUDED.data_type,
  required = EXCLUDED.required,
  is_title = EXCLUDED.is_title,
  is_primary_key = EXCLUDED.is_primary_key,
  datasource_column = EXCLUDED.datasource_column;

INSERT INTO manufacturing.link (
  api_name, name, inverse_api_name, inverse_name, source_type_id, target_type_id, via_property_id, cardinality
)
SELECT 'batch', 'Batch', 'flagLogs', 'Flag Logs', flag_type.id, batch_type.id, prop.id, 'many_to_one'
FROM manufacturing.object_type AS flag_type
JOIN manufacturing.object_type AS batch_type ON batch_type.api_name = 'batch'
JOIN manufacturing.property AS prop ON prop.object_type_id = flag_type.id AND prop.api_name = 'batchId'
WHERE flag_type.api_name = 'flagLog'
  AND NOT EXISTS (
    SELECT 1 FROM manufacturing.link AS existing
    WHERE existing.source_type_id = flag_type.id AND existing.api_name = 'batch'
  );

INSERT INTO manufacturing.action_type (object_type_id, api_name, name, description, parameter_schema)
SELECT ot.id,
  'flag',
  'Flag Batch',
  'Create an open operational flag for the batch without changing its status',
  '{
    "type": "object",
    "properties": {
      "reason": { "type": "string", "minLength": 1 },
      "severity": { "type": "string", "enum": ["low", "medium", "high"] }
    },
    "required": ["reason", "severity"],
    "additionalProperties": false
  }'::jsonb
FROM manufacturing.object_type AS ot
WHERE ot.api_name = 'batch'
  AND NOT EXISTS (
    SELECT 1 FROM manufacturing.action_type AS existing
    WHERE existing.object_type_id = ot.id AND existing.api_name = 'flag'
  );

COMMIT;
