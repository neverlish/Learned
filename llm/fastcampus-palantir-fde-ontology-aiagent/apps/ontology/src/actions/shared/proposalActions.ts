import { sql } from "kysely";
import {
  isInstanceSchema,
  isInstanceTable,
  META_SCHEMA,
  type Database,
} from "../../db.ts";
import { PROPOSAL_STATUSES } from "../../schema.ts";
import { businessActionHandlers } from "../registry.ts";
import { ActionError, type ActionHandler, withActionTransaction } from "../types.ts";

export interface ProposalDecisionParams {
  decisionNote?: string;
}

type Proposal = Database["manufacturing.proposal"];
type ActionRegistry = typeof businessActionHandlers;
type HandlerKey = keyof ActionRegistry;

function reviewableStatus(status: string): boolean {
  return status === PROPOSAL_STATUSES[0] || status === PROPOSAL_STATUSES[1];
}

async function decide(
  instance: Proposal,
  params: ProposalDecisionParams | undefined,
  context: Parameters<ActionHandler<Proposal, ProposalDecisionParams>>[2],
  approved: boolean,
): Promise<unknown> {
  if (params?.decisionNote !== undefined && typeof params.decisionNote !== "string") {
    throw new ActionError("decisionNote must be a string.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const proposal = await trx
      .selectFrom("manufacturing.proposal")
      .selectAll()
      .where("id", "=", instance.id)
      .forUpdate()
      .executeTakeFirst();
    if (!proposal) throw new ActionError(`Proposal ${instance.id} no longer exists.`, 409);
    if (!reviewableStatus(proposal.status)) {
      throw new ActionError(`Proposal ${instance.id} must be pending or escalated to be reviewed (status: '${proposal.status}').`, 409);
    }

    let actionResult: unknown;
    if (approved) {
      const separator = proposal.type.indexOf(".");
      const objectApiName = separator > 0 ? proposal.type.slice(0, separator) : "";
      const actionApiName = separator > 0 ? proposal.type.slice(separator + 1) : "";
      const key = proposal.type as HandlerKey;
      if (!objectApiName || !actionApiName || !Object.hasOwn(businessActionHandlers, key)) {
        throw new ActionError(`Proposal type '${proposal.type}' is not a registered action.`, 422);
      }

      const [objectType, action] = await Promise.all([
        trx.withSchema(META_SCHEMA).selectFrom("object_type").selectAll()
          .where("api_name", "=", objectApiName).executeTakeFirst(),
        trx.withSchema(META_SCHEMA).selectFrom("action_type").selectAll()
          .where("api_name", "=", actionApiName).executeTakeFirst(),
      ]);
      if (!objectType || !action || action.object_type_id !== objectType.id) {
        throw new ActionError(`Action metadata for '${proposal.type}' was not found.`, 409);
      }
      if (!isInstanceSchema(objectType.schema) || !isInstanceTable(objectType.datasource_table)) {
        throw new ActionError(`Action target type '${objectApiName}' has an unsupported datasource.`, 409);
      }

      const table = `${objectType.schema}.${objectType.datasource_table}` as const;
      const idProperty = await trx.withSchema(META_SCHEMA).selectFrom("property").selectAll()
        .where("object_type_id", "=", objectType.id)
        .where("is_primary_key", "=", true)
        .executeTakeFirst();
      if (!idProperty || !/^[a-z_][a-z0-9_]*$/.test(idProperty.datasource_column)) {
        throw new ActionError(`Action target type '${objectApiName}' has no valid primary key.`, 409);
      }
      const target = await trx.selectFrom(table).selectAll()
        .where(sql<boolean>`${sql.ref(idProperty.datasource_column)} = ${proposal.target_id}`)
        .executeTakeFirst();
      if (!target) throw new ActionError(`Target ${proposal.target_id} for proposal ${instance.id} was not found.`, 409);
      if (!proposal.params || typeof proposal.params !== "object" || Array.isArray(proposal.params)) {
        throw new ActionError(`Proposal ${instance.id} has invalid action parameters.`, 409);
      }

      const handler = businessActionHandlers[key] as ActionHandler<unknown, unknown>;
      actionResult = await handler(target, proposal.params, {
        db: trx,
        objectType,
        action,
        actor: context.callerIdentity ?? "system",
        callerIdentity: context.callerIdentity,
        authorizedByProposal: String(proposal.id),
      });
    }

    const reviewer = context.callerIdentity ?? "system";
    const reviewedAt = new Date();
    const updatedProposal = await trx
      .updateTable("manufacturing.proposal")
      .set({
        status: approved ? "approved" : "rejected",
        reviewed_by: reviewer,
        reviewed_at: reviewedAt,
        decision_note: params?.decisionNote ?? proposal.decision_note,
      })
      .where("id", "=", proposal.id)
      .returningAll()
      .executeTakeFirstOrThrow();

    await trx.withSchema("manufacturing").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: String(proposal.id),
      actor: reviewer,
      params: { ...(params?.decisionNote !== undefined ? { decisionNote: params.decisionNote } : {}) },
      result: approved ? { proposal: updatedProposal, actionResult } : updatedProposal,
    }).executeTakeFirst();

    return approved ? { proposal: updatedProposal, actionResult } : updatedProposal;
  });
}

export const proposalApprove: ActionHandler<Proposal, ProposalDecisionParams> = (instance, params, context) =>
  decide(instance, params, context, true);

export const proposalReject: ActionHandler<Proposal, ProposalDecisionParams> = (instance, params, context) =>
  decide(instance, params, context, false);

export interface ProposalEscalateParams {
  note: string;
}

export const proposalEscalate: ActionHandler<Proposal, ProposalEscalateParams> = async (instance, params, context) => {
  if (!params || typeof params.note !== "string" || !params.note.trim()) {
    throw new ActionError("note is required.");
  }

  return withActionTransaction(context.db, async (trx) => {
    const proposal = await trx.selectFrom("manufacturing.proposal").selectAll()
      .where("id", "=", instance.id).forUpdate().executeTakeFirst();
    if (!proposal) throw new ActionError(`Proposal ${instance.id} no longer exists.`, 409);
    if (proposal.status !== PROPOSAL_STATUSES[0]) {
      throw new ActionError(`Proposal ${instance.id} can only be escalated while pending.`, 409);
    }

    const reviewer = context.callerIdentity ?? "system";
    const reviewedAt = new Date();
    const updatedProposal = await trx.updateTable("manufacturing.proposal")
      .set({ status: "escalated", reviewed_by: reviewer, reviewed_at: reviewedAt, decision_note: params.note.trim() })
      .where("id", "=", proposal.id)
      .returningAll()
      .executeTakeFirstOrThrow();

    await trx.withSchema("manufacturing").insertInto("audit_log").values({
      action_type_id: context.action.id,
      action_api_name: context.action.api_name,
      target_type_id: context.objectType.id,
      target_type_api_name: context.objectType.api_name,
      target_id: String(proposal.id),
      actor: reviewer,
      params: { note: params.note.trim() },
      result: updatedProposal,
    }).executeTakeFirst();

    return updatedProposal;
  });
};

