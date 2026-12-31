import { initI18n } from "./i18n";
import { mountIslands } from "./islands";
import { mountCreateIsland } from "./create-island";
import { createLiveUpdates, mountLiveUpdates } from "./live-updates";
import { mountRoomIsland } from "./room-island";
import { mountComputerIsland } from "./computer-island";
import { mountSessionIsland, mountChatPanel } from "./session-island";
import { mountComposerIsland } from "./composer-island";
import { mountNotifyIsland } from "./notify-island";
import { mountMobileIsland } from "./mobile-island";
import { renderCardIsland } from "./cards-island";
import { mountModalIsland, mountSpaceMenu, mountInlineConfirm }
  from "./modal-island";
import { mountBotMenu, mountAppsPop, mountGlobalSearchButton }
  from "./menus-island";
import { mountVoiceIsland } from "./voice-island";
import { mountSplitPrintIsland } from "./split-print-island";
import { mountLiveBanner } from "./state-island";
import { mountShortcuts } from "./a11y";
import { mountNavIsland } from "./nav-island";
// Secondary surfaces (settings/profile/org/skills/apps/connect/
// usage/calendar/files/task) load as one lazy chunk on first use;
// proxies keep the host mount contract unchanged.
import {
  mountSettingsIsland, mountProfileIsland, mountOrgStageIsland,
  mountSkillsIsland, mountSkillsModal, mountAppsIsland,
  mountAppsError, mountAppsModal, mountConnectIsland,
  mountUsageIsland, mountApprovalTierIsland, renderCalendarIsland,
  renderFilesIsland, renderTaskIsland, renderEvidenceIsland,
  mountGlobalSearch, mountMemoryIsland, mountChannelsIsland,
  mountSkillRunIsland, mountToolsRunIsland,
} from "./secondary-loader";
initI18n();
(window as any).JarvisIslandsBoot = {
  mountIslands, mountCreateIsland, renderTaskIsland, renderEvidenceIsland,
  createLiveUpdates, mountLiveUpdates, mountRoomIsland, mountComputerIsland,
  mountConnectIsland, mountUsageIsland, mountApprovalTierIsland, mountProfileIsland,
  renderFilesIsland,
  mountSkillsIsland, mountSkillsModal, mountAppsIsland, mountAppsError, mountAppsModal,
  mountSessionIsland, mountChatPanel, mountComposerIsland,
  mountNotifyIsland, mountMobileIsland,
  mountSettingsIsland, mountOrgStageIsland, mountNavIsland, renderCardIsland,
  mountModalIsland, mountSpaceMenu, mountInlineConfirm, mountGlobalSearch,
  mountBotMenu, mountAppsPop, mountVoiceIsland, mountSplitPrintIsland,
  mountGlobalSearchButton, renderCalendarIsland,
  mountLiveBanner, mountShortcuts, mountMemoryIsland, mountChannelsIsland,
  mountSkillRunIsland, mountToolsRunIsland,
};
