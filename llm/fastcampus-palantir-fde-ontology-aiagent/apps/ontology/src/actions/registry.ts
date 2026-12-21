import { batchCancel } from "./manufacturing/batchCancel.ts";
import { batchDeferStart } from "./manufacturing/batchDeferStart.ts";
import { tankScheduleMaintenance } from "./manufacturing/tankScheduleMaintenance.ts";

// Exact, case-sensitive handler keys accepted by proposal.type.
export const businessActionHandlers = {
  "batch.cancel": batchCancel,
  "batch.deferStart": batchDeferStart,
  "tank.scheduleMaintenance": tankScheduleMaintenance,
};
