import { batchCancel } from "./manufacturing/batchCancel.ts";
import { batchDeferStart } from "./manufacturing/batchDeferStart.ts";
import { batchFlag } from "./manufacturing/batchFlag.ts";
import { batchExtendRest } from "./manufacturing/batchExtendRest.ts";
import { batchPlaceOnHold } from "./manufacturing/batchPlaceOnHold.ts";
import { batchScheduleEarlyTransfer } from "./manufacturing/batchScheduleEarlyTransfer.ts";
import { tankScheduleMaintenance } from "./manufacturing/tankScheduleMaintenance.ts";
import { claimAutoApprove } from "./insurance/claimAutoApprove.ts";
import { claimFlagDataIssue } from "./insurance/claimFlagDataIssue.ts";
import { claimRequestMoreInfo } from "./insurance/claimRequestMoreInfo.ts";

// Exact, case-sensitive handler keys accepted by proposal.type.
export const businessActionHandlers = {
  "batch.cancel": batchCancel,
  "batch.deferStart": batchDeferStart,
  "batch.flag": batchFlag,
  "batch.placeOnHold": batchPlaceOnHold,
  "batch.extendRest": batchExtendRest,
  "batch.scheduleEarlyTransfer": batchScheduleEarlyTransfer,
  "tank.scheduleMaintenance": tankScheduleMaintenance,
  "claim.autoApprove": claimAutoApprove,
  "claim.requestMoreInfo": claimRequestMoreInfo,
  "claim.flagDataIssue": claimFlagDataIssue,
};
