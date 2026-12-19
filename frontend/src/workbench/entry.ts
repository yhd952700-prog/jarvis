import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { renderTaskIsland } from "./task-island";
import { createLiveUpdates, mountLiveUpdates } from "./live-updates";
import { mountRoomIsland } from "./room-island";
import { mountComputerIsland } from "./computer-island";
import { mountConnectIsland } from "./connect-island";
import { mountUsageIsland, mountApprovalTierIsland } from "./model-usage-island";
(window as any).JarvisIslandsBoot = {
  mountIslands, mountCreateIsland, renderTaskIsland,
  createLiveUpdates, mountLiveUpdates, mountRoomIsland, mountComputerIsland,
  mountConnectIsland, mountUsageIsland, mountApprovalTierIsland,
};
