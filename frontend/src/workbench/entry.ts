import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { mountProfileIsland } from "./profile-island";
(window as any).JarvisIslandsBoot = { mountIslands, mountCreateIsland, mountProfileIsland };
