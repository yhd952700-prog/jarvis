import { initI18n } from "./i18n";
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
import { mountSkillsIsland, mountSkillsModal } from "./skills-island";
import { mountAppsIsland, mountAppsError, mountAppsModal } from "./apps-island";
import { mountSessionIsland, mountChatPanel } from "./session-island";
import { mountComposerIsland } from "./composer-island";
import { mountNotifyIsland } from "./notify-island";
import { mountMobileIsland } from "./mobile-island";
import { mountSettingsIsland } from "./settings-island";
import { mountOrgStageIsland } from "./org-stage-island";
import { renderCardIsland } from "./cards-island";
import { mountModalIsland, mountSpaceMenu, mountInlineConfirm }
  from "./modal-island";
import { mountGlobalSearch, mountGlobalSearchButton }
  from "./command-palette-island";
import { mountBotMenu, mountAppsPop } from "./menus-island";
import { mountVoiceIsland } from "./voice-island";
import { mountSplitPrintIsland } from "./split-print-island";
import { mountLiveBanner } from "./state-island";
import { mountShortcuts } from "./a11y";
initI18n();
import { renderCalendarIsland } from "./calendar-island";
(window as any).JarvisIslandsBoot = {
  mountIslands, mountCreateIsland, renderTaskIsland,
  createLiveUpdates, mountLiveUpdates, mountRoomIsland, mountComputerIsland,
  mountConnectIsland, mountUsageIsland, mountApprovalTierIsland, mountProfileIsland,
  renderFilesIsland,
  mountSkillsIsland, mountSkillsModal, mountAppsIsland, mountAppsError, mountAppsModal,
  mountSessionIsland, mountChatPanel, mountComposerIsland,
  mountNotifyIsland, mountMobileIsland,
  mountSettingsIsland, mountOrgStageIsland, renderCardIsland,
  mountModalIsland, mountSpaceMenu, mountInlineConfirm, mountGlobalSearch,
  mountBotMenu, mountAppsPop, mountVoiceIsland, mountSplitPrintIsland,
  mountGlobalSearchButton, renderCalendarIsland,
  mountLiveBanner, mountShortcuts,
};
