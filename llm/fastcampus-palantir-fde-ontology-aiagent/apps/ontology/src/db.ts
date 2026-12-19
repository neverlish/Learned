import { Kysely, PostgresDialect, type ColumnType, type Generated } from "kysely";
import pg from "pg";
import { getPostgresConnectionString } from "../../../postgres-connection.ts";

export interface ObjectTypeTable {
  id: Generated<string>;
  api_name: string;
  name: string;
  description: string | null;
  status: Generated<string>;
  visibility: Generated<string>;
  point_of_contact: string | null;
  edits_enabled: Generated<boolean>;
  schema: string;
  datasource_table: string;
}

export interface PropertyTable {
  id: Generated<string>;
  api_name: string;
  name: string;
  object_type_id: string;
  data_type: string;
  required: Generated<boolean>;
  is_title: Generated<boolean>;
  is_primary_key: Generated<boolean>;
  datasource_column: string;
}

export interface LinkTable {
  id: Generated<string>;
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
  id: Generated<string>;
  api_name: string;
  name: string;
  object_type_id: string;
  description: string;
  parameter_schema: unknown;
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

export interface Database {
  // These keys stay unqualified so the same interfaces work with withSchema().
  object_type: ObjectTypeTable;
  property: PropertyTable;
  link: LinkTable;
  action_type: ActionTypeTable;
  audit_log: AuditLogTable;
  "manufacturing.tank": {
    id: string;
    name: string;
    capacity: string;
    status: string;
    current_temperature: string | null;
    commissioned_at: Date | null;
  };
  "manufacturing.line": {
    id: string;
    name: string;
    status: string;
    commissioned_at: Date | null;
  };
  "manufacturing.batch": {
    id: string;
    recipe_id: string;
    target_volume: string;
    status: string;
    planned_start: Date;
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
}

export const META_SCHEMA = "manufacturing" as const;

export const INSTANCE_TABLES = {
  manufacturing: [
    "tank",
    "line",
    "batch",
    "bottling_run",
    "maintenance_log",
    "operator",
    "recipe",
    "quality_test",
  ],
} as const;

export type InstanceSchema = keyof typeof INSTANCE_TABLES;
export type InstanceTable = (typeof INSTANCE_TABLES)[InstanceSchema][number];
export type QualifiedInstanceTable = `manufacturing.${InstanceTable}`;

export function isInstanceSchema(value: string): value is InstanceSchema {
  return Object.hasOwn(INSTANCE_TABLES, value);
}

export function isInstanceTable(value: string): value is InstanceTable {
  return (INSTANCE_TABLES.manufacturing as readonly string[]).includes(value);
}

const connectionString = getPostgresConnectionString();

export const db = new Kysely<Database>({
  dialect: new PostgresDialect({
    pool: new pg.Pool({ connectionString }),
  }),
});
