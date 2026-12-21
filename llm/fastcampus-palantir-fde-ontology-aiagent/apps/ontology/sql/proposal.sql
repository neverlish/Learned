BEGIN;

CREATE TABLE IF NOT EXISTS manufacturing.proposal (
  id BIGSERIAL PRIMARY KEY,
  type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  params JSONB NOT NULL DEFAULT '{}'::jsonb,
  rationale TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'escalated', 'approved', 'rejected')),
  proposed_by TEXT NOT NULL,
  proposed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  reviewed_by TEXT,
  reviewed_at TIMESTAMPTZ,
  decision_note TEXT
);

INSERT INTO manufacturing.object_type (api_name, name, description, "schema", datasource_table)
VALUES ('proposal', 'Proposal', 'A proposed ontology action awaiting review', 'manufacturing', 'proposal')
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
  ('id', 'ID', 'integer', FALSE, FALSE, TRUE, 'id'),
  ('type', 'Type', 'string', TRUE, FALSE, FALSE, 'type'),
  ('targetId', 'Target ID', 'string', TRUE, FALSE, FALSE, 'target_id'),
  ('params', 'Parameters', 'json', TRUE, FALSE, FALSE, 'params'),
  ('rationale', 'Rationale', 'string', TRUE, FALSE, FALSE, 'rationale'),
  ('status', 'Status', 'string', TRUE, FALSE, FALSE, 'status'),
  ('proposedBy', 'Proposed By', 'string', TRUE, FALSE, FALSE, 'proposed_by'),
  ('proposedAt', 'Proposed At', 'datetime', TRUE, FALSE, FALSE, 'proposed_at'),
  ('reviewedBy', 'Reviewed By', 'string', FALSE, FALSE, FALSE, 'reviewed_by'),
  ('reviewedAt', 'Reviewed At', 'datetime', FALSE, FALSE, FALSE, 'reviewed_at'),
  ('decisionNote', 'Decision Note', 'string', FALSE, FALSE, FALSE, 'decision_note')
) AS p(api_name, name, data_type, required, is_title, is_primary_key, datasource_column)
JOIN manufacturing.object_type AS ot ON ot.api_name = 'proposal'
ON CONFLICT (object_type_id, api_name) DO UPDATE SET
  name = EXCLUDED.name,
  data_type = EXCLUDED.data_type,
  required = EXCLUDED.required,
  is_title = EXCLUDED.is_title,
  is_primary_key = EXCLUDED.is_primary_key,
  datasource_column = EXCLUDED.datasource_column;

INSERT INTO manufacturing.action_type (api_name, name, object_type_id, description, parameter_schema)
SELECT actions.api_name, actions.name, ot.id, actions.description, actions.parameter_schema::jsonb
FROM manufacturing.object_type AS ot
CROSS JOIN (VALUES
  ('approve', 'Approve Proposal', 'Approve this proposal and atomically execute its proposed action',
   '{"type":"object","properties":{"decisionNote":{"type":"string"}},"additionalProperties":false}'),
  ('reject', 'Reject Proposal', 'Reject this proposal without executing its proposed action',
   '{"type":"object","properties":{"decisionNote":{"type":"string"}},"additionalProperties":false}')
) AS actions(api_name, name, description, parameter_schema)
WHERE ot.api_name = 'proposal'
ON CONFLICT (api_name) DO UPDATE SET
  name = EXCLUDED.name,
  object_type_id = EXCLUDED.object_type_id,
  description = EXCLUDED.description,
  parameter_schema = EXCLUDED.parameter_schema;

COMMIT;
