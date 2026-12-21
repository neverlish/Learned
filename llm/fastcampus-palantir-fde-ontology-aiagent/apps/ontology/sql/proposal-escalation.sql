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
