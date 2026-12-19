import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { renderTaskIsland } from "./task-island";
import { createLiveUpdates, mountLiveUpdates } from "./live-updates";
import { mountRoomIsland } from "./room-island";
import { mountComputerIsland } from "./computer-island";
import { mountConnectIsland } from "./connect-island";
import { mountUsageIsland, mountApprovalTierIsland } from "./model-usage-island";
import { mountProfileIsland } from "./profile-island";
import { renderFilesIsland } from "./files-island";
(window as any).JarvisIslandsBoot = {
  mountIslands, mountCreateIsland, renderTaskIsland,
  createLiveUpdates, mountLiveUpdates, mountRoomIsland, mountComputerIsland,
  mountConnectIsland, mountUsageIsland, mountApprovalTierIsland, mountProfileIsland,
  renderFilesIsland,
};
