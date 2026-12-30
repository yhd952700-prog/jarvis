// Secondary islands lazy chunk: settings / profile / org stage /
// skills / apps / connect-model / usage / calendar / files / task
// surfaces are not needed for first-screen chat, so they ship as one
// standalone ES chunk (own React copy, same pattern as org-flow /
// assist) into ui2-clean/assets/secondary-islands.js, synced to
// ui2-workbench/assets/ by ui2-clean/sync-workbench.py, and are
// dynamic-imported by ./secondary-loader on first use. The
// first-screen IIFE bundle carries none of this weight (incl.
// FullCalendar and its @font-face).
export { mountSettingsIsland } from "./settings-island";
export { mountProfileIsland } from "./profile-island";
export { mountOrgStageIsland } from "./org-stage-island";
export { mountSkillsIsland, mountSkillsModal } from "./skills-island";
export {
  mountAppsIsland, mountAppsError, mountAppsModal,
} from "./apps-island";
export { mountConnectIsland } from "./connect-island";
export {
  mountUsageIsland, mountApprovalTierIsland,
} from "./model-usage-island";
export { renderFilesIsland } from "./files-island";
export { renderTaskIsland } from "./task-island";
export { renderEvidenceIsland } from "./evidence-island";
// Command palette dialog (downshift) lazy-loads here; only its
// entry button stays on the first screen (menus-island).
export { mountGlobalSearch } from "./command-palette-island";
export { mountMemoryIsland } from "./memory-island";
export { mountChannelsIsland } from "./channels-island";
export { mountSkillRunIsland } from "./skill-run-island";
export { mountToolsRunIsland } from "./tools-run-island";
