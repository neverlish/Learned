BEGIN;

CREATE SCHEMA IF NOT EXISTS manufacturing;

CREATE TABLE IF NOT EXISTS manufacturing.tank (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  capacity NUMERIC NOT NULL,
  status TEXT NOT NULL,
  current_temperature NUMERIC,
  commissioned_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS manufacturing.line (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  status TEXT NOT NULL,
  commissioned_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS manufacturing.operator (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  certifications TEXT[] NOT NULL DEFAULT '{}',
  shift TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS manufacturing.recipe (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  target_sugar_curve JSONB NOT NULL,
  fermentation_days INTEGER NOT NULL,
  required_ingredients TEXT[] NOT NULL DEFAULT '{}',
  notes TEXT
);

CREATE TABLE IF NOT EXISTS manufacturing.batch (
  id TEXT PRIMARY KEY,
  recipe_id TEXT NOT NULL REFERENCES manufacturing.recipe(id),
  target_volume NUMERIC NOT NULL,
  status TEXT NOT NULL,
  planned_start TIMESTAMPTZ NOT NULL,
  current_sugar_level NUMERIC,
  current_temperature NUMERIC,
  days_fermenting NUMERIC,
  assigned_tank_id TEXT REFERENCES manufacturing.tank(id),
  assigned_operator_id TEXT REFERENCES manufacturing.operator(id),
  last_operator_note TEXT
);

CREATE TABLE IF NOT EXISTS manufacturing.bottling_run (
  id TEXT PRIMARY KEY,
  batch_id TEXT NOT NULL REFERENCES manufacturing.batch(id),
  line_id TEXT NOT NULL REFERENCES manufacturing.line(id),
  planned_start TIMESTAMPTZ NOT NULL,
  status TEXT NOT NULL,
  assigned_operator_id TEXT REFERENCES manufacturing.operator(id)
);

CREATE TABLE IF NOT EXISTS manufacturing.maintenance_log (
  id TEXT PRIMARY KEY,
  target_type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  type TEXT NOT NULL,
  status TEXT NOT NULL,
  started_at TIMESTAMPTZ NOT NULL,
  completed_at TIMESTAMPTZ,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS manufacturing.quality_test (
  id TEXT PRIMARY KEY,
  batch_id TEXT NOT NULL REFERENCES manufacturing.batch(id),
  test_date TIMESTAMPTZ NOT NULL,
  ph NUMERIC NOT NULL,
  sugar_level NUMERIC NOT NULL,
  notes TEXT,
  tested_by TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS manufacturing.object_type (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  api_name TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT,
  status TEXT NOT NULL DEFAULT 'active',
  visibility TEXT NOT NULL DEFAULT 'public',
  point_of_contact TEXT,
  edits_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  "schema" TEXT NOT NULL,
  datasource_table TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS manufacturing.property (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  api_name TEXT NOT NULL,
  name TEXT NOT NULL,
  object_type_id UUID NOT NULL REFERENCES manufacturing.object_type(id) ON DELETE CASCADE,
  data_type TEXT NOT NULL,
  required BOOLEAN NOT NULL DEFAULT FALSE,
  is_title BOOLEAN NOT NULL DEFAULT FALSE,
  is_primary_key BOOLEAN NOT NULL DEFAULT FALSE,
  datasource_column TEXT NOT NULL,
  UNIQUE (object_type_id, api_name)
);

CREATE TABLE IF NOT EXISTS manufacturing.link (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  api_name TEXT NOT NULL,
  name TEXT NOT NULL,
  inverse_api_name TEXT NOT NULL,
  inverse_name TEXT NOT NULL,
  source_type_id UUID NOT NULL REFERENCES manufacturing.object_type(id) ON DELETE CASCADE,
  target_type_id UUID NOT NULL REFERENCES manufacturing.object_type(id) ON DELETE CASCADE,
  via_property_id UUID NOT NULL REFERENCES manufacturing.property(id) ON DELETE CASCADE,
  cardinality TEXT NOT NULL,
  UNIQUE (source_type_id, api_name)
);

CREATE TABLE IF NOT EXISTS manufacturing.action_type (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  api_name TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  object_type_id UUID NOT NULL REFERENCES manufacturing.object_type(id) ON DELETE CASCADE,
  description TEXT NOT NULL,
  parameter_schema JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS manufacturing.audit_log (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  action_type_id UUID NOT NULL REFERENCES manufacturing.action_type(id),
  action_api_name TEXT NOT NULL,
  target_type_id UUID NOT NULL REFERENCES manufacturing.object_type(id),
  target_type_api_name TEXT NOT NULL,
  target_id TEXT NOT NULL,
  actor TEXT NOT NULL,
  params JSONB NOT NULL DEFAULT '{}'::jsonb,
  result JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO manufacturing.object_type (api_name, name, description, "schema", datasource_table)
VALUES
  ('tank', 'Tank', 'Fermentation and storage tanks', 'manufacturing', 'tank'),
  ('line', 'Line', 'Bottling and production lines', 'manufacturing', 'line'),
  ('batch', 'Batch', 'Production batches', 'manufacturing', 'batch'),
  ('bottlingRun', 'Bottling Run', 'Bottling runs for production batches', 'manufacturing', 'bottling_run'),
  ('maintenanceLog', 'Maintenance Log', 'Maintenance records for manufacturing assets', 'manufacturing', 'maintenance_log'),
  ('operator', 'Operator', 'Manufacturing operators', 'manufacturing', 'operator'),
  ('recipe', 'Recipe', 'Production recipes', 'manufacturing', 'recipe'),
  ('qualityTest', 'Quality Test', 'Quality test results for batches', 'manufacturing', 'quality_test')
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
  ('tank', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('tank', 'name', 'Name', 'string', TRUE, TRUE, FALSE, 'name'),
  ('tank', 'capacity', 'Capacity', 'number', TRUE, FALSE, FALSE, 'capacity'),
  ('tank', 'status', 'Status', 'string', TRUE, FALSE, FALSE, 'status'),
  ('tank', 'currentTemperature', 'Current Temperature', 'number', FALSE, FALSE, FALSE, 'current_temperature'),
  ('tank', 'commissionedAt', 'Commissioned At', 'datetime', FALSE, FALSE, FALSE, 'commissioned_at'),
  ('line', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('line', 'name', 'Name', 'string', TRUE, TRUE, FALSE, 'name'),
  ('line', 'status', 'Status', 'string', TRUE, FALSE, FALSE, 'status'),
  ('line', 'commissionedAt', 'Commissioned At', 'datetime', FALSE, FALSE, FALSE, 'commissioned_at'),
  ('batch', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('batch', 'recipeId', 'Recipe', 'string', TRUE, FALSE, FALSE, 'recipe_id'),
  ('batch', 'targetVolume', 'Target Volume', 'number', TRUE, FALSE, FALSE, 'target_volume'),
  ('batch', 'status', 'Status', 'string', TRUE, FALSE, FALSE, 'status'),
  ('batch', 'plannedStart', 'Planned Start', 'datetime', TRUE, FALSE, FALSE, 'planned_start'),
  ('batch', 'currentSugarLevel', 'Current Sugar Level', 'number', FALSE, FALSE, FALSE, 'current_sugar_level'),
  ('batch', 'currentTemperature', 'Current Temperature', 'number', FALSE, FALSE, FALSE, 'current_temperature'),
  ('batch', 'daysFermenting', 'Days Fermenting', 'number', FALSE, FALSE, FALSE, 'days_fermenting'),
  ('batch', 'assignedTankId', 'Assigned Tank', 'string', FALSE, FALSE, FALSE, 'assigned_tank_id'),
  ('batch', 'assignedOperatorId', 'Assigned Operator', 'string', FALSE, FALSE, FALSE, 'assigned_operator_id'),
  ('batch', 'lastOperatorNote', 'Last Operator Note', 'string', FALSE, FALSE, FALSE, 'last_operator_note'),
  ('bottlingRun', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('bottlingRun', 'batchId', 'Batch', 'string', TRUE, FALSE, FALSE, 'batch_id'),
  ('bottlingRun', 'lineId', 'Line', 'string', TRUE, FALSE, FALSE, 'line_id'),
  ('bottlingRun', 'plannedStart', 'Planned Start', 'datetime', TRUE, FALSE, FALSE, 'planned_start'),
  ('bottlingRun', 'status', 'Status', 'string', TRUE, FALSE, FALSE, 'status'),
  ('bottlingRun', 'assignedOperatorId', 'Assigned Operator', 'string', FALSE, FALSE, FALSE, 'assigned_operator_id'),
  ('maintenanceLog', 'id', 'ID', 'string', TRUE, TRUE, TRUE, 'id'),
  ('maintenanceLog', 'targetType', 'Target Type', 'string', TRUE, FALSE, FALSE, 'target_type'),
  ('maintenanceLog', 'targetId', 'Target ID', 'string', TRUE, FALSE, FALSE, 'target_id'),
  ('maintenanceLog', 'type', 'Type', 'string', TRUE, FALSE, FALSE, 'type'),
  ('maintenanceLog', 'status', 'Status', 'string', TRUE, FALSE, FALSE, 'status'),
  ('maintenanceLog', 'startedAt', 'Started At', 'datetime', TRUE, FALSE, FALSE, 'started_at'),
  ('maintenanceLog', 'completedAt', 'Completed At', 'datetime', FALSE, FALSE, FALSE, 'completed_at'),
  ('maintenanceLog', 'notes', 'Notes', 'string', FALSE, FALSE, FALSE, 'notes'),
  ('operator', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('operator', 'name', 'Name', 'string', TRUE, TRUE, FALSE, 'name'),
  ('operator', 'certifications', 'Certifications', 'string[]', TRUE, FALSE, FALSE, 'certifications'),
  ('operator', 'shift', 'Shift', 'string', TRUE, FALSE, FALSE, 'shift'),
  ('recipe', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('recipe', 'name', 'Name', 'string', TRUE, TRUE, FALSE, 'name'),
  ('recipe', 'targetSugarCurve', 'Target Sugar Curve', 'json', TRUE, FALSE, FALSE, 'target_sugar_curve'),
  ('recipe', 'fermentationDays', 'Fermentation Days', 'integer', TRUE, FALSE, FALSE, 'fermentation_days'),
  ('recipe', 'requiredIngredients', 'Required Ingredients', 'string[]', TRUE, FALSE, FALSE, 'required_ingredients'),
  ('recipe', 'notes', 'Notes', 'string', FALSE, FALSE, FALSE, 'notes'),
  ('qualityTest', 'id', 'ID', 'string', TRUE, FALSE, TRUE, 'id'),
  ('qualityTest', 'batchId', 'Batch', 'string', TRUE, FALSE, FALSE, 'batch_id'),
  ('qualityTest', 'testDate', 'Test Date', 'datetime', TRUE, FALSE, FALSE, 'test_date'),
  ('qualityTest', 'ph', 'pH', 'number', TRUE, FALSE, FALSE, 'ph'),
  ('qualityTest', 'sugarLevel', 'Sugar Level', 'number', TRUE, FALSE, FALSE, 'sugar_level'),
  ('qualityTest', 'notes', 'Notes', 'string', FALSE, FALSE, FALSE, 'notes'),
  ('qualityTest', 'testedBy', 'Tested By', 'string', TRUE, FALSE, FALSE, 'tested_by')
) AS p(object_api_name, api_name, name, data_type, required, is_title, is_primary_key, datasource_column)
JOIN manufacturing.object_type AS ot ON ot.api_name = p.object_api_name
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
SELECT l.api_name, l.name, l.inverse_api_name, l.inverse_name, source.id, target.id, prop.id, l.cardinality
FROM (VALUES
  ('assignedTank', 'Assigned Tank', 'assignedBatches', 'Assigned Batches', 'batch', 'tank', 'assignedTankId', 'many_to_one'),
  ('assignedOperator', 'Assigned Operator', 'assignedBatches', 'Assigned Batches', 'batch', 'operator', 'assignedOperatorId', 'many_to_one'),
  ('recipe', 'Recipe', 'batches', 'Batches', 'batch', 'recipe', 'recipeId', 'many_to_one'),
  ('batch', 'Batch', 'bottlingRuns', 'Bottling Runs', 'bottlingRun', 'batch', 'batchId', 'many_to_one'),
  ('line', 'Line', 'bottlingRuns', 'Bottling Runs', 'bottlingRun', 'line', 'lineId', 'many_to_one'),
  ('batch', 'Batch', 'qualityTests', 'Quality Tests', 'qualityTest', 'batch', 'batchId', 'many_to_one')
) AS l(api_name, name, inverse_api_name, inverse_name, source_api_name, target_api_name, property_api_name, cardinality)
JOIN manufacturing.object_type AS source ON source.api_name = l.source_api_name
JOIN manufacturing.object_type AS target ON target.api_name = l.target_api_name
JOIN manufacturing.property AS prop ON prop.object_type_id = source.id AND prop.api_name = l.property_api_name
ON CONFLICT (source_type_id, api_name) DO UPDATE SET
  name = EXCLUDED.name,
  inverse_api_name = EXCLUDED.inverse_api_name,
  inverse_name = EXCLUDED.inverse_name,
  source_type_id = EXCLUDED.source_type_id,
  target_type_id = EXCLUDED.target_type_id,
  via_property_id = EXCLUDED.via_property_id,
  cardinality = EXCLUDED.cardinality;

INSERT INTO manufacturing.action_type (api_name, name, object_type_id, description, parameter_schema)
SELECT
  'deferStart',
  'Defer Start',
  ot.id,
  'Postpone the batch''s planned start date',
  '{
    "type": "object",
    "properties": {
      "newPlannedStart": { "type": "string", "format": "date-time" }
    },
    "required": ["newPlannedStart"],
    "additionalProperties": false
  }'::jsonb
FROM manufacturing.object_type AS ot
WHERE ot.api_name = 'batch'
ON CONFLICT (api_name) DO UPDATE SET
  name = EXCLUDED.name,
  object_type_id = EXCLUDED.object_type_id,
  description = EXCLUDED.description,
  parameter_schema = EXCLUDED.parameter_schema;

INSERT INTO manufacturing.tank (id, name, capacity, status, current_temperature, commissioned_at)
VALUES ('T-12', 'Fermenter 12', 5000, 'fermenting', 18.5, '2021-04-15T08:00:00Z')
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  capacity = EXCLUDED.capacity,
  status = EXCLUDED.status,
  current_temperature = EXCLUDED.current_temperature,
  commissioned_at = EXCLUDED.commissioned_at;

INSERT INTO manufacturing.recipe (id, name, target_sugar_curve, fermentation_days, required_ingredients, notes)
VALUES (
  'REC-LAGER-V3',
  'Lager V3',
  '[{"day":0,"sugarLevel":14.0},{"day":3,"sugarLevel":9.5},{"day":7,"sugarLevel":4.0},{"day":12,"sugarLevel":2.0}]'::jsonb,
  12,
  ARRAY['malted barley', 'hops', 'water', 'yeast']::text[],
  'Cool fermentation lager recipe'
)
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  target_sugar_curve = EXCLUDED.target_sugar_curve,
  fermentation_days = EXCLUDED.fermentation_days,
  required_ingredients = EXCLUDED.required_ingredients,
  notes = EXCLUDED.notes;

INSERT INTO manufacturing.operator (id, name, certifications, shift)
VALUES ('OP-104', 'Park Kyungwon', ARRAY['fermentation', 'food_safety']::text[], 'day')
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  certifications = EXCLUDED.certifications,
  shift = EXCLUDED.shift;

INSERT INTO manufacturing.batch (
  id, recipe_id, target_volume, status, planned_start, current_sugar_level,
  current_temperature, days_fermenting, assigned_tank_id, assigned_operator_id, last_operator_note
)
VALUES (
  'B-2105', 'REC-LAGER-V3', 4200, 'fermenting', NOW() - INTERVAL '4 days',
  7.2, 18.5, 4, 'T-12', 'OP-104', 'Fermentation progressing normally.'
)
ON CONFLICT (id) DO UPDATE SET
  recipe_id = EXCLUDED.recipe_id,
  target_volume = EXCLUDED.target_volume,
  status = EXCLUDED.status,
  planned_start = EXCLUDED.planned_start,
  current_sugar_level = EXCLUDED.current_sugar_level,
  current_temperature = EXCLUDED.current_temperature,
  days_fermenting = EXCLUDED.days_fermenting,
  assigned_tank_id = EXCLUDED.assigned_tank_id,
  assigned_operator_id = EXCLUDED.assigned_operator_id,
  last_operator_note = EXCLUDED.last_operator_note;

INSERT INTO manufacturing.batch (
  id, recipe_id, target_volume, status, planned_start, current_sugar_level,
  current_temperature, days_fermenting, assigned_tank_id, assigned_operator_id, last_operator_note
)
VALUES (
  'B-2106', 'REC-LAGER-V3', 3600, 'queued', NOW() + INTERVAL '2 days',
  NULL, NULL, NULL, NULL, NULL, 'Queued and awaiting tank assignment.'
)
ON CONFLICT (id) DO UPDATE SET
  recipe_id = EXCLUDED.recipe_id,
  target_volume = EXCLUDED.target_volume,
  status = EXCLUDED.status,
  planned_start = EXCLUDED.planned_start,
  current_sugar_level = EXCLUDED.current_sugar_level,
  current_temperature = EXCLUDED.current_temperature,
  days_fermenting = EXCLUDED.days_fermenting,
  assigned_tank_id = EXCLUDED.assigned_tank_id,
  assigned_operator_id = EXCLUDED.assigned_operator_id,
  last_operator_note = EXCLUDED.last_operator_note;

INSERT INTO manufacturing.batch (
  id, recipe_id, target_volume, status, planned_start, current_sugar_level,
  current_temperature, days_fermenting, assigned_tank_id, assigned_operator_id, last_operator_note
)
VALUES (
  'B-2130', 'REC-LAGER-V3', 3000, 'queued', '2026-05-01T09:00:00Z',
  NULL, NULL, NULL, NULL, NULL, 'Queued for production.'
)
ON CONFLICT (id) DO UPDATE SET
  recipe_id = EXCLUDED.recipe_id,
  target_volume = EXCLUDED.target_volume,
  status = EXCLUDED.status,
  planned_start = EXCLUDED.planned_start,
  current_sugar_level = EXCLUDED.current_sugar_level,
  current_temperature = EXCLUDED.current_temperature,
  days_fermenting = EXCLUDED.days_fermenting,
  assigned_tank_id = EXCLUDED.assigned_tank_id,
  assigned_operator_id = EXCLUDED.assigned_operator_id,
  last_operator_note = EXCLUDED.last_operator_note;

COMMIT;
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

UPDATE manufacturing.property AS property
SET required = FALSE
FROM manufacturing.object_type AS object_type
WHERE object_type.id = property.object_type_id
  AND object_type.api_name = 'proposal'
  AND property.api_name = 'id';
BEGIN;

ALTER TABLE manufacturing.proposal
  DROP CONSTRAINT IF EXISTS proposal_status_check;
ALTER TABLE manufacturing.proposal
  ADD CONSTRAINT proposal_status_check CHECK (status IN ('pending', 'escalated', 'approved', 'rejected'));

INSERT INTO manufacturing.action_type (object_type_id, api_name, name, description, parameter_schema)
SELECT ot.id,
  'escalate',
  'Escalate Proposal',
  'Escalate a pending proposal with a note for further human review',
  '{
    "type": "object",
    "properties": { "note": { "type": "string", "minLength": 1 } },
    "required": ["note"],
    "additionalProperties": false
  }'::jsonb
FROM manufacturing.object_type AS ot
WHERE ot.api_name = 'proposal'
  AND NOT EXISTS (
    SELECT 1 FROM manufacturing.action_type AS existing
    WHERE existing.object_type_id = ot.id AND existing.api_name = 'escalate'
  );

COMMIT;
