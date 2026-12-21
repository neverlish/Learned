BEGIN;

ALTER TABLE manufacturing.action_type
  ADD COLUMN IF NOT EXISTS allowed_callers TEXT[];

UPDATE manufacturing.action_type AS action
SET allowed_callers = ARRAY['brewmaster-lee', 'verification-agent']::TEXT[]
FROM manufacturing.object_type AS object_type
WHERE action.object_type_id = object_type.id
  AND object_type.api_name = 'proposal'
  AND action.api_name = 'approve';

CREATE TABLE IF NOT EXISTS manufacturing.access_log (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  caller_identity TEXT NOT NULL,
  action_type TEXT NOT NULL,
  target_type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  decision TEXT NOT NULL CHECK (decision IN ('allowed', 'denied')),
  reason TEXT NOT NULL,
  "timestamp" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMIT;
