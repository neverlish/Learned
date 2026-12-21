BEGIN;

ALTER TABLE insurance.policy
  ADD COLUMN IF NOT EXISTS start_date TIMESTAMPTZ NOT NULL DEFAULT '2025-01-01T00:00:00Z',
  ADD COLUMN IF NOT EXISTS end_date TIMESTAMPTZ NOT NULL DEFAULT '2030-01-01T00:00:00Z',
  ADD COLUMN IF NOT EXISTS reporting_window_days INTEGER NOT NULL DEFAULT 30;
ALTER TABLE insurance.coverage_clause ADD COLUMN IF NOT EXISTS limit_amount NUMERIC;

CREATE TABLE IF NOT EXISTS insurance.claim (
  id TEXT PRIMARY KEY,
  policy_id TEXT REFERENCES insurance.policy(id),
  status TEXT NOT NULL,
  incident_date TIMESTAMPTZ NOT NULL,
  filed_date TIMESTAMPTZ NOT NULL,
  documents_complete BOOLEAN NOT NULL DEFAULT FALSE,
  amount_claimed NUMERIC NOT NULL CHECK (amount_claimed >= 0)
);
CREATE TABLE IF NOT EXISTS insurance.data_issue (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES insurance.claim(id),
  reason TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('open','resolved'))
);

UPDATE insurance.coverage_clause SET limit_amount=CASE id
  WHEN 'CL-AUTO-COLLISION-GRANT' THEN 50000
  WHEN 'CL-AUTO-COMP-GRANT' THEN 30000
  WHEN 'CL-AUTO-THEFT-GRANT' THEN 40000
  ELSE limit_amount
END
WHERE id IN ('CL-AUTO-COLLISION-GRANT','CL-AUTO-COMP-GRANT','CL-AUTO-THEFT-GRANT');

INSERT INTO insurance.object_type (api_name,name,description,"schema",datasource_table) VALUES
  ('claim','Claim','Insurance claim and review state','insurance','claim'),
  ('dataIssue','Data Issue','Data-quality issue flagged on a claim','insurance','data_issue')
ON CONFLICT (api_name) DO UPDATE SET name=EXCLUDED.name,description=EXCLUDED.description,"schema"=EXCLUDED."schema",datasource_table=EXCLUDED.datasource_table;

INSERT INTO insurance.property (object_type_id,api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
SELECT ot.id,p.api_name,p.name,p.data_type,p.required,p.is_title,p.is_primary_key,p.datasource_column
FROM (VALUES
  ('policy','startDate','Start Date','datetime',TRUE,FALSE,FALSE,'start_date'),
  ('policy','endDate','End Date','datetime',TRUE,FALSE,FALSE,'end_date'),
  ('policy','reportingWindowDays','Reporting Window Days','integer',TRUE,FALSE,FALSE,'reporting_window_days'),
  ('coverageClause','limitAmount','Limit Amount','number',FALSE,FALSE,FALSE,'limit_amount'),
  ('claim','id','ID','string',TRUE,TRUE,TRUE,'id'),
  ('claim','policyId','Policy','string',FALSE,FALSE,FALSE,'policy_id'),
  ('claim','status','Status','enum',TRUE,FALSE,FALSE,'status'),
  ('claim','incidentDate','Incident Date','datetime',TRUE,FALSE,FALSE,'incident_date'),
  ('claim','filedDate','Filed Date','datetime',TRUE,FALSE,FALSE,'filed_date'),
  ('claim','documentsComplete','Documents Complete','boolean',TRUE,FALSE,FALSE,'documents_complete'),
  ('claim','amountClaimed','Amount Claimed','number',TRUE,FALSE,FALSE,'amount_claimed'),
  ('dataIssue','id','ID','string',TRUE,TRUE,TRUE,'id'),
  ('dataIssue','claimId','Claim','string',TRUE,FALSE,FALSE,'claim_id'),
  ('dataIssue','reason','Reason','text',TRUE,FALSE,FALSE,'reason'),
  ('dataIssue','status','Status','enum',TRUE,FALSE,FALSE,'status')
) AS p(type_api,api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
JOIN insurance.object_type ot ON ot.api_name=p.type_api
ON CONFLICT (object_type_id,api_name) DO UPDATE SET name=EXCLUDED.name,data_type=EXCLUDED.data_type,required=EXCLUDED.required,is_title=EXCLUDED.is_title,is_primary_key=EXCLUDED.is_primary_key,datasource_column=EXCLUDED.datasource_column;

INSERT INTO insurance.link (api_name,name,inverse_api_name,inverse_name,source_type_id,target_type_id,via_property_id,cardinality)
SELECT l.api_name,l.name,l.inverse_api_name,l.inverse_name,s.id,t.id,p.id,l.cardinality
FROM (VALUES
  ('policy','Policy','claims','Claims','claim','policy','policyId','many_to_one'),
  ('claim','Claim','dataIssues','Data Issues','dataIssue','claim','claimId','many_to_one')
) AS l(api_name,name,inverse_api_name,inverse_name,source_api,target_api,property_api,cardinality)
JOIN insurance.object_type s ON s.api_name=l.source_api
JOIN insurance.object_type t ON t.api_name=l.target_api
JOIN insurance.property p ON p.object_type_id=s.id AND p.api_name=l.property_api
ON CONFLICT (source_type_id,api_name) DO UPDATE SET name=EXCLUDED.name,inverse_api_name=EXCLUDED.inverse_api_name,inverse_name=EXCLUDED.inverse_name,target_type_id=EXCLUDED.target_type_id,via_property_id=EXCLUDED.via_property_id,cardinality=EXCLUDED.cardinality;

INSERT INTO insurance.action_type (api_name,name,object_type_id,description,parameter_schema)
SELECT a.api_name,a.name,ot.id,a.description,a.parameter_schema::jsonb
FROM (VALUES
  ('autoApprove','Auto Approve','Automatically approve a filed claim only when its policy, dates, documents, amount, and cited clause limit validate.','{"type":"object","required":["reason","citedClauseIds","approvedAmount"],"properties":{"reason":{"type":"string","minLength":1},"citedClauseIds":{"type":"array","minItems":1,"items":{"type":"string","minLength":1}},"approvedAmount":{"type":"number","exclusiveMinimum":0}},"additionalProperties":false}'),
  ('requestMoreInfo','Request More Information','Move a filed claim to pending review and record the reason and requested information.','{"type":"object","required":["reason","requestedInfo"],"properties":{"reason":{"type":"string","minLength":1},"requestedInfo":{"type":"string","minLength":1}},"additionalProperties":false}'),
  ('flagDataIssue','Flag Data Issue','Create an open data-quality issue linked to this claim without changing its status.','{"type":"object","required":["reason"],"properties":{"reason":{"type":"string","minLength":1}},"additionalProperties":false}')
) AS a(api_name,name,description,parameter_schema)
JOIN insurance.object_type ot ON ot.api_name='claim'
ON CONFLICT (api_name) DO UPDATE SET name=EXCLUDED.name,object_type_id=EXCLUDED.object_type_id,description=EXCLUDED.description,parameter_schema=EXCLUDED.parameter_schema;

COMMIT;
