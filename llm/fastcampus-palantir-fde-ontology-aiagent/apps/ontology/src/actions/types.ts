import type { Kysely } from "kysely";
import type { ActionTypeTable, Database, ObjectTypeTable } from "../db.ts";

export interface ActionContext {
  db: Kysely<Database>;
  objectType: ObjectTypeTable;
  action: ActionTypeTable;
  actor: string;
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
