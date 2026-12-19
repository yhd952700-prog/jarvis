import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { mountRoomIsland } from "./room-island";
import { mountComputerIsland } from "./computer-island";
(window as any).JarvisIslandsBoot = {
  mountIslands, mountCreateIsland, mountRoomIsland, mountComputerIsland,
};
