import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { mountConnectIsland } from "./connect-island";
import { mountUsageIsland, mountApprovalTierIsland } from "./model-usage-island";
(window as any).JarvisIslandsBoot = {
  mountIslands, mountCreateIsland, mountConnectIsland,
  mountUsageIsland, mountApprovalTierIsland,
};
