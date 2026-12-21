BEGIN;

CREATE SCHEMA IF NOT EXISTS insurance;

CREATE TABLE IF NOT EXISTS insurance.customer (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS insurance.policy_template (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  product_type TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS insurance.policy (
  id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES insurance.customer(id),
  policy_template_id TEXT NOT NULL REFERENCES insurance.policy_template(id),
  policy_type TEXT NOT NULL,
  status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS insurance.coverage_clause (
  id TEXT PRIMARY KEY,
  policy_template_id TEXT REFERENCES insurance.policy_template(id),
  policy_id TEXT REFERENCES insurance.policy(id),
  effect TEXT NOT NULL,
  category TEXT NOT NULL,
  overrides_clause_id TEXT,
  text TEXT NOT NULL,
  CHECK (policy_template_id IS NOT NULL OR policy_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS insurance.customer_inquiry (
  id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES insurance.customer(id),
  question TEXT NOT NULL,
  incident_facts TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS insurance.object_type (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), api_name TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL, description TEXT, status TEXT NOT NULL DEFAULT 'active',
  visibility TEXT NOT NULL DEFAULT 'public', point_of_contact TEXT,
  edits_enabled BOOLEAN NOT NULL DEFAULT TRUE, "schema" TEXT NOT NULL, datasource_table TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS insurance.property (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), api_name TEXT NOT NULL, name TEXT NOT NULL,
  object_type_id UUID NOT NULL REFERENCES insurance.object_type(id) ON DELETE CASCADE,
  data_type TEXT NOT NULL, required BOOLEAN NOT NULL DEFAULT FALSE, is_title BOOLEAN NOT NULL DEFAULT FALSE,
  is_primary_key BOOLEAN NOT NULL DEFAULT FALSE, datasource_column TEXT NOT NULL,
  UNIQUE (object_type_id, api_name)
);
CREATE TABLE IF NOT EXISTS insurance.link (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), api_name TEXT NOT NULL, name TEXT NOT NULL,
  inverse_api_name TEXT NOT NULL, inverse_name TEXT NOT NULL,
  source_type_id UUID NOT NULL REFERENCES insurance.object_type(id) ON DELETE CASCADE,
  target_type_id UUID NOT NULL REFERENCES insurance.object_type(id) ON DELETE CASCADE,
  via_property_id UUID NOT NULL REFERENCES insurance.property(id) ON DELETE CASCADE,
  cardinality TEXT NOT NULL, UNIQUE (source_type_id, api_name)
);
CREATE TABLE IF NOT EXISTS insurance.action_type (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), api_name TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
  object_type_id UUID NOT NULL REFERENCES insurance.object_type(id) ON DELETE CASCADE,
  description TEXT NOT NULL, parameter_schema JSONB NOT NULL
);
CREATE TABLE IF NOT EXISTS insurance.audit_log (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(), action_type_id UUID NOT NULL REFERENCES insurance.action_type(id),
  action_api_name TEXT NOT NULL, target_type_id UUID NOT NULL REFERENCES insurance.object_type(id),
  target_type_api_name TEXT NOT NULL, target_id TEXT NOT NULL, actor TEXT NOT NULL,
  params JSONB NOT NULL DEFAULT '{}'::jsonb, result JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO insurance.object_type (api_name,name,description,"schema",datasource_table) VALUES
  ('customer','Customer','Insurance customer','insurance','customer'),
  ('policyTemplate','Policy Template','Reusable policy terms','insurance','policy_template'),
  ('policy','Policy','Customer insurance policy','insurance','policy'),
  ('coverageClause','Coverage Clause','Template terms, exclusions, conditions, and policy riders','insurance','coverage_clause'),
  ('customerInquiry','Customer Inquiry','Customer question and stated incident facts','insurance','customer_inquiry')
ON CONFLICT (api_name) DO UPDATE SET name=EXCLUDED.name,description=EXCLUDED.description,"schema"=EXCLUDED."schema",datasource_table=EXCLUDED.datasource_table;

INSERT INTO insurance.property (object_type_id,api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
SELECT ot.id,p.api_name,p.name,p.data_type,p.required,p.is_title,p.is_primary_key,p.datasource_column
FROM (VALUES
  ('customer','id','ID','string',TRUE,FALSE,TRUE,'id'),('customer','name','Name','string',TRUE,TRUE,FALSE,'name'),
  ('policyTemplate','id','ID','string',TRUE,FALSE,TRUE,'id'),('policyTemplate','name','Name','string',TRUE,TRUE,FALSE,'name'),('policyTemplate','productType','Product Type','string',TRUE,FALSE,FALSE,'product_type'),
  ('policy','id','ID','string',TRUE,FALSE,TRUE,'id'),('policy','customerId','Customer','string',TRUE,FALSE,FALSE,'customer_id'),('policy','policyTemplateId','Policy Template','string',TRUE,FALSE,FALSE,'policy_template_id'),('policy','policyType','Policy Type','string',TRUE,FALSE,FALSE,'policy_type'),('policy','status','Status','enum',TRUE,FALSE,FALSE,'status'),
  ('coverageClause','id','ID','string',TRUE,FALSE,TRUE,'id'),('coverageClause','policyTemplateId','Policy Template','string',FALSE,FALSE,FALSE,'policy_template_id'),('coverageClause','policyId','Policy','string',FALSE,FALSE,FALSE,'policy_id'),('coverageClause','effect','Effect','enum',TRUE,FALSE,FALSE,'effect'),('coverageClause','category','Category','string',TRUE,FALSE,FALSE,'category'),('coverageClause','overridesClauseId','Overrides Clause','string',FALSE,FALSE,FALSE,'overrides_clause_id'),('coverageClause','text','Clause Text','text',TRUE,FALSE,FALSE,'text'),
  ('customerInquiry','id','ID','string',TRUE,FALSE,TRUE,'id'),('customerInquiry','customerId','Customer','string',TRUE,FALSE,FALSE,'customer_id'),('customerInquiry','question','Question','text',TRUE,TRUE,FALSE,'question'),('customerInquiry','incidentFacts','Incident Facts','text',TRUE,FALSE,FALSE,'incident_facts')
) AS p(type_api,api_name,name,data_type,required,is_title,is_primary_key,datasource_column)
JOIN insurance.object_type ot ON ot.api_name=p.type_api
ON CONFLICT (object_type_id,api_name) DO UPDATE SET name=EXCLUDED.name,data_type=EXCLUDED.data_type,required=EXCLUDED.required,is_title=EXCLUDED.is_title,is_primary_key=EXCLUDED.is_primary_key,datasource_column=EXCLUDED.datasource_column;

INSERT INTO insurance.link (api_name,name,inverse_api_name,inverse_name,source_type_id,target_type_id,via_property_id,cardinality)
SELECT l.api_name,l.name,l.inverse_api_name,l.inverse_name,s.id,t.id,p.id,l.cardinality
FROM (VALUES
 ('customer','Customer','policies','Policies','policy','customer','customerId','many_to_one'),
 ('policyTemplate','Policy Template','policies','Policies','policy','policyTemplate','policyTemplateId','many_to_one'),
 ('customer','Customer','inquiries','Inquiries','customerInquiry','customer','customerId','many_to_one')
) AS l(api_name,name,inverse_api_name,inverse_name,source_api,target_api,property_api,cardinality)
JOIN insurance.object_type s ON s.api_name=l.source_api
JOIN insurance.object_type t ON t.api_name=l.target_api
JOIN insurance.property p ON p.object_type_id=s.id AND p.api_name=l.property_api
ON CONFLICT (source_type_id,api_name) DO UPDATE SET name=EXCLUDED.name,inverse_api_name=EXCLUDED.inverse_api_name,inverse_name=EXCLUDED.inverse_name,target_type_id=EXCLUDED.target_type_id,via_property_id=EXCLUDED.via_property_id,cardinality=EXCLUDED.cardinality;

INSERT INTO insurance.policy_template (id,name,product_type) VALUES ('TPL-AUTO-01','Everyday Auto','auto')
ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name,product_type=EXCLUDED.product_type;
INSERT INTO insurance.customer (id,name) VALUES
 ('CUST-501','Avery Chen'),('CUST-502','Morgan Patel'),('CUST-503','Riley Kim'),('CUST-504','Jordan Lee')
ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name;
INSERT INTO insurance.policy (id,customer_id,policy_template_id,policy_type,status) VALUES
 ('POL-501','CUST-501','TPL-AUTO-01','auto','active'),('POL-502','CUST-502','TPL-AUTO-01','auto','active'),
 ('POL-503','CUST-503','TPL-AUTO-01','auto','active'),('POL-504','CUST-504','TPL-AUTO-01','auto','active')
ON CONFLICT (id) DO UPDATE SET customer_id=EXCLUDED.customer_id,policy_template_id=EXCLUDED.policy_template_id,policy_type=EXCLUDED.policy_type,status=EXCLUDED.status;

INSERT INTO insurance.coverage_clause (id,policy_template_id,policy_id,effect,category,overrides_clause_id,text) VALUES
 ('CL-AUTO-COLLISION-GRANT','TPL-AUTO-01',NULL,'grant','collision',NULL,'We cover sudden, accidental physical damage to the insured vehicle caused by collision with another vehicle or object.'),
 ('CL-AUTO-COMP-GRANT','TPL-AUTO-01',NULL,'grant','comprehensive',NULL,'We cover sudden accidental physical loss or damage from events other than collision, subject to the exclusions below.'),
 ('CL-AUTO-FLOOD-EXCLUSION','TPL-AUTO-01',NULL,'exclusion','flood',NULL,'We do not cover engine or vehicle damage caused by floodwater entering the vehicle.'),
 ('CL-AUTO-GLASS-EXCLUSION','TPL-AUTO-01',NULL,'exclusion','glass',NULL,'Standalone chips and cracks to vehicle glass are excluded unless a policy rider expressly restores this coverage.'),
 ('CL-AUTO-THEFT-GRANT','TPL-AUTO-01',NULL,'grant','theft',NULL,'We cover theft of the insured vehicle, subject to the vehicle-security exclusion.'),
 ('CL-AUTO-KEYS-EXCLUSION','TPL-AUTO-01',NULL,'exclusion','theft_security',NULL,'Theft is excluded when the vehicle was left unlocked with its keys inside.'),
 ('CL-RIDER-GLASS-503',NULL,'POL-503','grant','glass','CL-AUTO-GLASS-EXCLUSION','Glass rider: for this policy, we cover repair or replacement of windshield and window glass, overriding CL-AUTO-GLASS-EXCLUSION.')
ON CONFLICT (id) DO UPDATE SET policy_template_id=EXCLUDED.policy_template_id,policy_id=EXCLUDED.policy_id,effect=EXCLUDED.effect,category=EXCLUDED.category,overrides_clause_id=EXCLUDED.overrides_clause_id,text=EXCLUDED.text;

INSERT INTO insurance.customer_inquiry (id,customer_id,question,incident_facts) VALUES
 ('INQ-501','CUST-501','Will my auto policy cover the damage to my car after I accidentally collided with another vehicle?','The insured vehicle sustained physical damage in an accidental collision with another vehicle. No intentional act is reported.'),
 ('INQ-502','CUST-502','Will my policy cover the engine damage after floodwater entered my parked car?','The vehicle was parked and sustained engine damage after floodwater entered it.'),
 ('INQ-503','CUST-503','Is a cracked windshield covered under my auto policy?','A falling tree branch cracked the windshield. The vehicle was not otherwise damaged.'),
 ('INQ-504','CUST-504','Will my insurer cover the theft of my car?','The car was stolen overnight from outside the customer’s residence. The inquiry does not state whether it was locked or whether the keys were left inside.')
ON CONFLICT (id) DO UPDATE SET customer_id=EXCLUDED.customer_id,question=EXCLUDED.question,incident_facts=EXCLUDED.incident_facts;

COMMIT;
