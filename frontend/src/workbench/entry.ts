import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { renderTaskIsland } from "./task-island";
import { createLiveUpdates, mountLiveUpdates } from "./live-updates";
(window as any).JarvisIslandsBoot = {
  mountIslands,
  mountCreateIsland,
  renderTaskIsland,
  createLiveUpdates,
  mountLiveUpdates,
};
