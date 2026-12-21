BEGIN;

ALTER TABLE insurance.claim ADD COLUMN IF NOT EXISTS narrative TEXT NOT NULL DEFAULT '';
INSERT INTO insurance.property (object_type_id,api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
SELECT id,'narrative','Claim Narrative','text',TRUE,FALSE,FALSE,'narrative'
FROM insurance.object_type WHERE api_name='claim'
ON CONFLICT (object_type_id,api_name) DO UPDATE SET name=EXCLUDED.name,data_type=EXCLUDED.data_type,required=EXCLUDED.required,datasource_column=EXCLUDED.datasource_column;

INSERT INTO insurance.coverage_clause (id,policy_template_id,policy_id,effect,category,overrides_clause_id,text,limit_amount) VALUES
 ('CL-AUTO-DRIVER-IDENTITY-COND','TPL-AUTO-01',NULL,'condition','driver_identity',NULL,'For collision claims, the driver identity and whether that person was the named insured or a permissive driver must be established before coverage can be determined.',NULL)
ON CONFLICT (id) DO UPDATE SET policy_template_id=EXCLUDED.policy_template_id,policy_id=EXCLUDED.policy_id,effect=EXCLUDED.effect,category=EXCLUDED.category,overrides_clause_id=EXCLUDED.overrides_clause_id,text=EXCLUDED.text,limit_amount=EXCLUDED.limit_amount;

INSERT INTO insurance.claim (id,policy_id,status,incident_date,filed_date,documents_complete,amount_claimed,narrative) VALUES
 ('CLM-401','POL-501','filed','2026-12-19T15:00:00Z','2026-12-20T12:00:00Z',TRUE,2500,'Named insured Avery Chen was driving and accidentally collided with another vehicle at an intersection. The police report identifies Avery as the driver. The vehicle has $2,500 in collision damage; required documents are complete.'),
 ('CLM-402','POL-502','filed','2026-12-18T09:00:00Z','2026-12-19T11:00:00Z',TRUE,8200,'The vehicle was damaged in an accidental collision with another vehicle. The police report and claim narrative do not identify who was driving or whether the driver was the named insured or a permissive driver. Documents are otherwise complete.'),
 ('CLM-403',NULL,'filed','2026-12-17T10:00:00Z','2026-12-18T10:00:00Z',TRUE,1200,'The customer reports accidental collision damage and says the repair estimate is $1,200. The claim record has no policy reference.')
ON CONFLICT (id) DO UPDATE SET policy_id=EXCLUDED.policy_id,status=EXCLUDED.status,incident_date=EXCLUDED.incident_date,filed_date=EXCLUDED.filed_date,documents_complete=EXCLUDED.documents_complete,amount_claimed=EXCLUDED.amount_claimed,narrative=EXCLUDED.narrative;

CREATE TABLE IF NOT EXISTS insurance.proposal (
  id BIGSERIAL PRIMARY KEY,
  type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  params JSONB NOT NULL DEFAULT '{}'::jsonb,
  rationale TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','escalated','approved','rejected')),
  proposed_by TEXT NOT NULL,
  proposed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  reviewed_by TEXT,
  reviewed_at TIMESTAMPTZ,
  decision_note TEXT
);
INSERT INTO insurance.object_type (api_name,name,description,"schema",datasource_table)
VALUES ('proposal','Proposal','A proposed ontology action awaiting review','insurance','proposal')
ON CONFLICT (api_name) DO UPDATE SET name=EXCLUDED.name,description=EXCLUDED.description,"schema"=EXCLUDED."schema",datasource_table=EXCLUDED.datasource_table;

INSERT INTO insurance.property (object_type_id,api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
SELECT ot.id,p.api_name,p.name,p.data_type,p.required,p.is_title,p.is_primary_key,p.datasource_column
FROM (VALUES
 ('id','ID','integer',FALSE,FALSE,TRUE,'id'),('type','Action Type','string',TRUE,TRUE,FALSE,'type'),
 ('targetId','Target ID','string',TRUE,FALSE,FALSE,'target_id'),('params','Parameters','json',TRUE,FALSE,FALSE,'params'),
 ('rationale','Rationale','text',TRUE,FALSE,FALSE,'rationale'),('status','Status','enum',TRUE,FALSE,FALSE,'status'),
 ('proposedBy','Proposed By','string',TRUE,FALSE,FALSE,'proposed_by'),('proposedAt','Proposed At','datetime',TRUE,FALSE,FALSE,'proposed_at'),
 ('reviewedBy','Reviewed By','string',FALSE,FALSE,FALSE,'reviewed_by'),('reviewedAt','Reviewed At','datetime',FALSE,FALSE,FALSE,'reviewed_at'),
 ('decisionNote','Decision Note','text',FALSE,FALSE,FALSE,'decision_note')
) AS p(api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
JOIN insurance.object_type ot ON ot.api_name='proposal'
ON CONFLICT (object_type_id,api_name) DO UPDATE SET name=EXCLUDED.name,data_type=EXCLUDED.data_type,required=EXCLUDED.required,is_title=EXCLUDED.is_title,is_primary_key=EXCLUDED.is_primary_key,datasource_column=EXCLUDED.datasource_column;

INSERT INTO insurance.action_type (api_name,name,object_type_id,description,parameter_schema)
SELECT a.api_name,a.name,ot.id,a.description,a.parameter_schema::jsonb
FROM (VALUES
 ('approve','Approve Proposal','Approve this proposal and atomically execute its proposed action.','{"type":"object","properties":{"decisionNote":{"type":"string"}},"additionalProperties":false}'),
 ('reject','Reject Proposal','Reject this proposal without executing its proposed action.','{"type":"object","properties":{"decisionNote":{"type":"string"}},"additionalProperties":false}'),
 ('escalate','Escalate Proposal','Escalate this pending proposal for further review.','{"type":"object","required":["note"],"properties":{"note":{"type":"string","minLength":1}},"additionalProperties":false}')
) AS a(api_name,name,description,parameter_schema)
JOIN insurance.object_type ot ON ot.api_name='proposal'
ON CONFLICT (api_name) DO UPDATE SET name=EXCLUDED.name,object_type_id=EXCLUDED.object_type_id,description=EXCLUDED.description,parameter_schema=EXCLUDED.parameter_schema;

COMMIT;
