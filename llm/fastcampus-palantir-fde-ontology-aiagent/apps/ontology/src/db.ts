import { Kysely, PostgresDialect, type ColumnType, type Generated } from "kysely";
import pg from "pg";
import { getPostgresConnectionString } from "../../../postgres-connection.ts";

export interface ObjectTypeTable {
  id: string;
  api_name: string;
  name: string;
  description: string | null;
  status: string;
  visibility: string;
  point_of_contact: string | null;
  edits_enabled: boolean;
  schema: string;
  datasource_table: string;
}

export interface PropertyTable {
  id: string;
  api_name: string;
  name: string;
  object_type_id: string;
  data_type: string;
  required: boolean;
  is_title: boolean;
  is_primary_key: boolean;
  datasource_column: string;
}

export interface LinkTable {
  id: string;
  api_name: string;
  name: string;
  inverse_api_name: string;
  inverse_name: string;
  source_type_id: string;
  target_type_id: string;
  via_property_id: string;
  cardinality: string;
}

export interface ActionTypeTable {
  id: string;
  api_name: string;
  name: string;
  object_type_id: string;
  description: string;
  parameter_schema: unknown;
  allowed_callers: string[] | null;
}

export interface AuditLogTable {
  id: Generated<string>;
  action_type_id: string;
  action_api_name: string;
  target_type_id: string;
  target_type_api_name: string;
  target_id: string;
  actor: string;
  params: ColumnType<unknown, unknown | undefined, unknown>;
  result: ColumnType<unknown, unknown | undefined, unknown>;
  created_at: Generated<Date>;
}

export interface AccessLogTable {
  id: Generated<string>;
  caller_identity: string;
  action_type: string;
  target_type: string;
  target_id: string;
  decision: "allowed" | "denied";
  reason: string;
  timestamp: Generated<Date>;
}

export interface Database {
  // These keys stay unqualified so the same interfaces work with withSchema().
  object_type: ObjectTypeTable;
  property: PropertyTable;
  link: LinkTable;
  action_type: ActionTypeTable;
  audit_log: AuditLogTable;
  access_log: AccessLogTable;
  "manufacturing.tank": {
    id: string;
    name: string;
    capacity: string;
    status: string;
    current_temperature: string | null;
    commissioned_at: Date | null;
    brewery_id: string;
  };
  "manufacturing.brewery": {
    id: string;
    name: string;
    is_default: boolean;
  };
  "manufacturing.line": {
    id: string;
    name: string;
    status: string;
    commissioned_at: Date | null;
    brewery_id: string;
  };
  "manufacturing.batch": {
    id: string;
    recipe_id: string;
    target_volume: string;
    status: string;
    planned_start: Date;
    planned_transfer_at: Date | null;
    current_sugar_level: string | null;
    current_temperature: string | null;
    days_fermenting: string | null;
    assigned_tank_id: string | null;
    assigned_operator_id: string | null;
    last_operator_note: string | null;
  };
  "manufacturing.bottling_run": {
    id: string;
    batch_id: string;
    line_id: string;
    planned_start: Date;
    status: string;
    assigned_operator_id: string | null;
  };
  "manufacturing.maintenance_log": {
    id: string;
    target_type: string;
    target_id: string;
    type: string;
    status: string;
    started_at: Date;
    completed_at: Date | null;
    notes: string | null;
  };
  "manufacturing.operator": {
    id: string;
    name: string;
    certifications: Generated<string[]>;
    shift: string;
  };
  "manufacturing.recipe": {
    id: string;
    name: string;
    target_sugar_curve: unknown;
    fermentation_days: number;
    required_ingredients: Generated<string[]>;
    notes: string | null;
  };
  "manufacturing.quality_test": {
    id: string;
    batch_id: string;
    test_date: Date;
    ph: string;
    sugar_level: string;
    notes: string | null;
    tested_by: string;
  };
  "manufacturing.proposal": {
    id: string;
    type: string;
    target_id: string;
    params: unknown;
    rationale: string;
    status: "pending" | "escalated" | "approved" | "rejected";
    proposed_by: string;
    proposed_at: Date;
    reviewed_by: string | null;
    reviewed_at: Date | null;
    decision_note: string | null;
  };
  "manufacturing.flag_log": {
    id: string;
    batch_id: string;
    reason: string;
    severity: "low" | "medium" | "high";
    status: "open" | "resolved" | "dismissed";
    flagged_by: string;
    flagged_at: Date;
    resolved_at: Date | null;
  };
  "insurance.customer": { id: string; name: string };
  "insurance.policy_template": { id: string; name: string; product_type: string };
  "insurance.policy": { id: string; customer_id: string; policy_template_id: string; policy_type: string; status: string; start_date: Date; end_date: Date; reporting_window_days: number };
  "insurance.coverage_clause": { id: string; policy_template_id: string | null; policy_id: string | null; effect: string; category: string; overrides_clause_id: string | null; text: string; limit_amount: string | null };
  "insurance.customer_inquiry": { id: string; customer_id: string; question: string; incident_facts: string };
  "insurance.claim": { id: string; policy_id: string | null; status: string; incident_date: Date; filed_date: Date; documents_complete: boolean; amount_claimed: string; narrative: string };
  "insurance.data_issue": { id: string; claim_id: string; reason: string; status: "open" | "resolved" };
  "insurance.proposal": {
    id: string;
    type: string;
    target_id: string;
    params: unknown;
    rationale: string;
    status: "pending" | "escalated" | "approved" | "rejected";
    proposed_by: string;
    proposed_at: Date;
    reviewed_by: string | null;
    reviewed_at: Date | null;
    decision_note: string | null;
  };
}

export const ACTIVE_ONTOLOGY_SCHEMA = "manufacturing" as const;
export const META_SCHEMA = ACTIVE_ONTOLOGY_SCHEMA;
export const INSTANCE_SCHEMAS = [ACTIVE_ONTOLOGY_SCHEMA] as const;

export const INSTANCE_TABLES = {
  insurance: [
    "customer",
    "policy_template",
    "policy",
    "coverage_clause",
    "customer_inquiry",
    "claim",
    "data_issue",
    "proposal",
  ],
  manufacturing: [
    "tank",
    "brewery",
    "line",
    "batch",
    "bottling_run",
    "maintenance_log",
    "operator",
    "recipe",
    "quality_test",
    "proposal",
    "flag_log",
  ],
} as const;

export type InstanceSchema = (typeof INSTANCE_SCHEMAS)[number];
export type InstanceTable = (typeof INSTANCE_TABLES)[InstanceSchema][number];
export type QualifiedInstanceTable = `${InstanceSchema}.${InstanceTable}`;

export function isInstanceSchema(value: string): value is InstanceSchema {
  return (INSTANCE_SCHEMAS as readonly string[]).includes(value);
}

export function isInstanceTable(value: string): value is InstanceTable {
  return (INSTANCE_TABLES[ACTIVE_ONTOLOGY_SCHEMA] as readonly string[]).includes(value);
}

const connectionString = getPostgresConnectionString();

export const db = new Kysely<Database>({
  dialect: new PostgresDialect({
    pool: new pg.Pool({ connectionString }),
  }),
});
