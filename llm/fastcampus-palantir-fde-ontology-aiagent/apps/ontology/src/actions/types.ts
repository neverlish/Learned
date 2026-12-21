import type { Kysely, Transaction } from "kysely";
import type { ActionTypeTable, Database, ObjectTypeTable } from "../db.ts";

export interface ActionContext {
  db: Kysely<Database> | Transaction<Database>;
  objectType: ObjectTypeTable;
  action: ActionTypeTable;
  actor: string;
  callerIdentity?: string;
  authorizedByProposal?: string;
}

export function withActionTransaction<T>(
  db: ActionContext["db"],
  callback: (trx: Transaction<Database>) => Promise<T>,
): Promise<T> {
  if (db.isTransaction) return callback(db as Transaction<Database>);
  return (db as Kysely<Database>).transaction().execute(callback);
}

export type ActionHandler<TInstance, TParams> = (
  instance: TInstance,
  params: TParams | undefined,
  context: ActionContext,
) => Promise<unknown>;

export class ActionError extends Error {
  readonly status: 409 | 422;

  constructor(
    message: string,
    status: 409 | 422 = 422,
  ) {
    super(message);
    this.name = "ActionError";
    this.status = status;
  }
}
