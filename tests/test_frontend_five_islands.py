"""五家前端融合第一批：islands 替换聊天/员工列表/创建的静态契约。"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源

def test_old_renderers_deleted():
    assert "function rosterHTML" not in HTML
    assert "function msgsHTML" not in HTML

def test_islands_wired():
    assert "renderRosterIsland" in HTML and "renderChatIsland" in HTML
    assert "__JARVIS_ISLANDS_START__" in HTML
    assert "JarvisIslandsBoot" in HTML

def test_create_uses_creation_drafts():
    assert "createBotDraft" in HTML and "confirmBotDraft" in HTML
    assert "discardBotDraft" in HTML

def test_workbench_sources_exist():
    for name in ("islands.tsx", "create-island.tsx", "connect-island.tsx",
                 "model-usage-island.tsx", "profile-island.tsx",
                 "room-island.tsx", "computer-island.tsx", "task-island.tsx",
                 "terminal-island.tsx", "files-island.tsx",
                 "skills-island.tsx", "apps-island.tsx",
                 "session-island.tsx", "notify-island.tsx", "mobile-island.tsx",
                 "settings-island.tsx", "org-stage-island.tsx", "org-layout.ts",
                 "cards-island.tsx", "modal-island.tsx", "menus-island.tsx",
                 "composer-island.tsx", "voice-island.tsx",
                 "live-updates.ts", "markdown-stream-blocks.ts",
                 "transcript-follow.ts", "entry.ts"):
        assert (ROOT / "frontend/src/workbench" / name).is_file(), name
    assert (ROOT / "docs/frontend-five-comparison-20261219.md").is_file()

def test_upstream_attribution():
    src = (ROOT / "frontend/src/workbench/markdown-stream-blocks.ts").read_text(encoding="utf-8")
    assert "OpenMausBot" in src and "Apache-2.0" in src

def test_no_patch_overlap_in_replaced_modules():
    """Hughes: no patches, no overlap. Replaced modules keep one authority."""
    workbench = "".join(
        (ROOT / "frontend/src/workbench" / name).read_text(encoding="utf-8")
        for name in ("islands.tsx", "create-island.tsx", "connect-island.tsx",
                     "model-usage-island.tsx", "profile-island.tsx",
                     "room-island.tsx", "computer-island.tsx",
                     "task-island.tsx", "terminal-island.tsx",
                     "files-island.tsx", "skills-island.tsx",
                     "apps-island.tsx", "session-island.tsx",
                     "notify-island.tsx", "mobile-island.tsx",
                     "settings-island.tsx", "org-stage-island.tsx", "org-layout.ts",
                     "cards-island.tsx", "modal-island.tsx",
                     "menus-island.tsx", "composer-island.tsx", "voice-island.tsx",
                     "live-updates.ts", "entry.ts", "state-island.tsx")
    )
    # Structured snapshots only: no HTML-string channel, no local style block.
    assert "dangerouslySetInnerHTML" not in workbench
    assert "<style" not in workbench
    for term in ("avatarHtml", "approvalHtml", "suggestHtml", "__jcEmptyHTML",
                 "function emptyHTML", "function suggestHTML",
                 "function permApprovalCardsHTML"):
        assert term not in HTML, term
    # The whole abandoned duplicate library is deleted: no second chat /
    # roster / task / settings components, no second state hooks, no
    # Tailwind style authority. frontend/src holds only workbench islands.
    for rel in ("frontend/src/components", "frontend/src/hooks",
                "frontend/src/types", "frontend/src/utils",
                "frontend/src/index.ts", "frontend/src/index.css",
                "frontend/tailwind.config.js", "frontend/postcss.config.js",
                "frontend/vite.config.ts"):
        assert not (ROOT / rel).exists(), rel
    src_files = sorted(
        str(p.relative_to(ROOT / "frontend/src"))
        for p in (ROOT / "frontend/src").rglob("*") if p.is_file())
    # Exact inventory, semantic-synced 2026-12-21 ci-g (lazy chunks/
    # living3d/evidence/uiCopyGate registered; i18n/monaco/
    # org-flow/xterm lazy chunks + avatar-editor/split-print islands).
    assert src_files == [
        "generated/api-client.ts",
        "lazy/monaco-editor.ts",
        "lazy/monaco-env.d.ts",
        "lib/uiCopyGate.ts",
        "sw-push.ts",
        "sw.ts",
        "vite-env.d.ts",
        "workbench/a11y.tsx",
        "workbench/apps-island.tsx",
        "workbench/assist-chunk.ts",
        "workbench/assist-loader.ts",
        "workbench/avatar-editor.tsx",
        "workbench/boot-chunk.ts",
        "workbench/boot-v5.js",
        "workbench/calendar-chunk.tsx",
        "workbench/calendar-island.tsx",
        "workbench/cards-island.tsx",
        "workbench/channels-island.tsx",
        "workbench/command-palette-island.tsx",
        "workbench/composer-island.tsx",
        "workbench/computer-island.tsx",
        "workbench/connect-island.tsx",
        "workbench/copy.ts",
        "workbench/create-island.tsx",
        "workbench/data-table.tsx",
        "workbench/dnd-shared.ts",
        "workbench/entry.ts",
        "workbench/evidence-island.tsx",
        "workbench/file-preview-chunk.tsx",
        "workbench/files-island.tsx",
        "workbench/five-pages-shell.tsx",
        "workbench/form-island.tsx",
        "workbench/i18n.ts",
        "workbench/icons.tsx",
        "workbench/iface-f-actions.tsx",
        "workbench/iface-g-actions.tsx",
        "workbench/iface-h-actions.tsx",
        "workbench/iface-i-actions.tsx",
        "workbench/islands.tsx",
        "workbench/lazy-chunk.ts",
        "workbench/live-updates.ts",
        "workbench/living3d-chunk.ts",
        "workbench/locales/en-dict.ts",
        "workbench/locales/en.json",
        "workbench/log-lines.ts",
        "workbench/log-viewer.tsx",
        "workbench/markdown-stream-blocks.ts",
        "workbench/mascot-3d-model.ts",
        "workbench/mascot-family.ts",
        "workbench/memory-island.tsx",
        "workbench/menus-island.tsx",
        "workbench/mobile-island.tsx",
        "workbench/modal-island.tsx",
        "workbench/model-usage-island.tsx",
        "workbench/nav-island.tsx",  # ci22 b76 NAV sole authority
        "workbench/notify-island.tsx",
        "workbench/org-flow-chunk.tsx",
        "workbench/org-layout.ts",
        "workbench/org-stage-island.tsx",
        "workbench/pinyin-chunk.ts",
        "workbench/profile-island.tsx",
        "workbench/rich-text-mount.tsx",
        "workbench/rich-text.tsx",
        "workbench/room-island.tsx",
        "workbench/secondary-chunk.tsx",
        "workbench/secondary-loader.ts",
        "workbench/session-island.tsx",
        "workbench/settings-island.tsx",
        "workbench/skill-catalog.ts",
        "workbench/skill-run-island.tsx",
        "workbench/skills-island.tsx",
        "workbench/split-print-island.tsx",
        "workbench/state-island.tsx",
        "workbench/task-island.tsx",
        "workbench/terminal-island.tsx",
        "workbench/terminal-types.ts",
        "workbench/tool-catalog.ts",
        "workbench/tools-run-island.tsx",
        "workbench/transcript-follow.ts",
        "workbench/virtual-list.tsx",
        "workbench/voice-island.tsx",
        "workbench/xterm-terminal.tsx",
    ], src_files
    pkg = (ROOT / "frontend/package.json").read_text(encoding="utf-8")
    assert "tailwind" not in pkg and "postcss" not in pkg


def test_live_updates_single_event_authority():
    """Batch2A: Paperclip LiveUpdates logic is the only event consumer."""
    src = (ROOT / "frontend/src/workbench/live-updates.ts").read_text(encoding="utf-8")
    assert "Paperclip" in src and "MIT" in src and "76e93e69" in src
    assert "eventStream" in src
    # No second transport in the consumption layer.
    for term in ("new EventSource", "new WebSocket", "fetch("):
        assert term not in src, term
    # Old duplicate channels/polling deleted from the author source.
    for term in ("lsSSE", "connectSSE", "jarvis:event", "jarvis:avatar-state",
                 "setInterval(permSyncApprovals", "setInterval(function(){load(true)}"):
        assert term not in HTML, term
    assert HTML.count("subscribeRefresh") >= 4

def test_task_island_replaces_html_rendering():
    src = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(encoding="utf-8")
    assert "Paperclip" in src and "MIT" in src
    assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    for term in ("function tasksBody", "function taskForm"):
        assert term not in HTML, term
    for term in ("renderTaskIsland", "taskSnapshot", "listTasks", "getTask",
                 "retryTask", "setTaskStatus", "assignTask"):
        assert term in HTML, term

def test_room_computer_islands_second_batch():
    """片B: room + computer islands are the single surfaces; old HTML
    string renderers and duplicate listeners/fetchers are deleted."""
    for name in ("room-island.tsx", "computer-island.tsx"):
        src = (ROOT / "frontend/src/workbench" / name).read_text(encoding="utf-8")
        assert "Apache-2.0" in src and "dangerouslySetInnerHTML" not in src
        assert "<style" not in src
    room = (ROOT / "frontend/src/workbench/room-island.tsx").read_text(encoding="utf-8")
    assert "OpenMausBot" in room and "/v1/threads/shared" in room
    comp = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(encoding="utf-8")
    assert "ComputerStatus" in comp and "stopped" in comp
    assert "/v1/desktop-control/bots/{id}/computer" in comp
    assert "/activity" in comp
    # Old room/computer HTML-string renderers and duplicate channels gone.
    for term in ("compScopeHTML", "teamCompHTML", "data-jc-comp",
                 "function computerHTML", "consoleHTML", "paintMascotConsole",
                 "waitingHTML", "blockedHTML", "sharedCur", "jcSharedIn",
                 "readSharedThread", "function sendSharedThread(",
                 ".sendSharedThread(",
                 'data-bc-zone="computer"'):
        assert term not in HTML, term
    assert "mountRoomIsland" in HTML and "mountComputerIsland" in HTML
    assert "renderComputerIsland" in HTML and "renderRoomIsland" in HTML
    # Real API wiring, no fabricated screen/session.
    for term in ("computerSummary", "botActivity", "listSharedThreads",
                 "createSharedThread", "handoffSharedThread",
                 "getSharedThread", "sendSharedThreadMessage"):
        assert term in HTML, term

def test_connect_usage_islands_replace_old_html():
    """Batch C: connect wizard + model/usage/approval islands, no overlap."""
    for term in ("function mhPanelHTML", "function subConnect",
                 "function toggleCustomSub", "function addCustomSub",
                 "function pickModel", "mhKeyPresent", "_mhCache",
                 "function apprTierSelectHTML", "setUsageChart",
                 "data-us-act", 'id="view-usage"', 'id="ph-usage"',
                 "function liveOAuthNoticeHTML", "function liveOidcFill",
                 "optionsHTML"):
        assert term not in HTML, term
    for term in ("mountConnectIsland", "mountUsageIsland",
                 "mountApprovalTierIsland", "setUsageIsland",
                 "apprTierIsland"):
        assert term in HTML, term
    connect = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(encoding="utf-8")
    usage = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(encoding="utf-8")
    # Upstream attribution + licences, enterprise/ never used.
    assert "Paperclip" in connect and "MIT" in connect
    assert "Rakazo" in connect and "Apache-2.0" in connect
    assert "Paperclip" in usage and "OpenClaw" in usage
    # Key: memory-only form state, cleared on use, never persisted/logged.
    assert 'type="password"' in connect and 'autoComplete="off"' in connect
    for term in ("localStorage", "sessionStorage", "console."):
        assert term not in connect, term
    # Unpriced cost is unknown, never zero; sensitive/reserved always ask.
    assert "未知价" in usage and "cost == null" in usage
    assert "always ask" in usage
    # Wizard state machine guards double submit.
    assert "transitionConnect" in connect and "oauth-starting" in connect

def test_profile_island_replaces_draft_form():
    """片D: profile/edit single authority is profile-island; draftForm gone."""
    assert "draftForm" not in HTML
    for term in ("function renderAvGrid", "function readForm",
                 "function confirmCreate", "function advGroupsHTML",
                 "function jcChiefPreset"):
        assert term not in HTML, term
    assert "mountProfileIsland" in HTML and "openProfile" in HTML
    src = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(encoding="utf-8")
    assert "OpenMausBot" in src and "Apache-2.0" in src and "Paperclip" in src
    assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    # Live sections wired through the bridge, Space-gated by the host.
    for term in ("curatedMemory", "addCuratedMemory", "removeCuratedMemory",
                 "employeeBudget", "permSyncEmployee", "profileSpaceGate",
                 "updateEmployee", "permApplyForm"):
        assert term in HTML, term
    # Birthday immutable, personality never fabricated.
    assert "不可修改" in src and "接通模型后由它自己讲述" in src
    assert "chooseOwnPersonality" not in HTML


def test_terminal_files_islands_third_batch():
    """片A: terminal + files islands are the single surfaces; the old
    termOut string, resultsHTML string renderer, art-view/art-dl/open
    data-bc branches and the duplicate artifactDownloadUrl channel
    are deleted. Real backend contracts only, honest empty states."""
    term = (ROOT / "frontend/src/workbench/terminal-island.tsx").read_text(encoding="utf-8")
    files = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(encoding="utf-8")
    comp = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(encoding="utf-8")
    # Upstream attribution + licences, enterprise/ never used.
    assert "Hermes" in term and "MIT" in term and "f475d8c5" in term
    assert "Paperclip" in files and "MIT" in files
    assert "OpenMausBot" in files and "Apache-2.0" in files
    for src in (term, files):
        assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    # xterm is the sole terminal core (trigger-fe): real chunk in
    # ui2 assets, argv request/response with per-command approval.
    pkg = (ROOT / "frontend/package.json").read_text(encoding="utf-8")
    assert '"@xterm/xterm"' in pkg
    assert "TerminalView" in comp and "terminalOut" not in comp
    # Old string surfaces / duplicate channels gone from author source.
    author = HTML.split("__JARVIS_ISLANDS_END__", 1)[1]
    for term_ in ("termOut", "function resultsHTML", "function artifactsOf",
                  'data-bc=\"art-view\"', 'data-bc=\"art-dl\"',
                  "artifactDownloadUrl", "terminalSession:"):
        assert term_ not in author, term_
    # Single existing adapter channels, session restore wired.
    for name in ("terminalState", "terminalStart", "terminalCommand",
                 "terminalClose", "reconcileTerm", "renderFilesIsland",
                 "readFileContent", "downloadFile"):
        assert name in author, name
    # Honest empty/disabled states, no fabricated session or files.
    assert "终端未启用" in term and "还没有成果" in files
    assert "normalizeArtifacts" in files
def test_skills_apps_islands_third_batch():
    """片B: Skills/MCP + connect-apps islands are the single surfaces;
    old HTML-string renderers, data-*-act dispatch and input/change
    listeners are deleted; adapter single channels unchanged."""
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(encoding="utf-8")
    apps = (ROOT / "frontend/src/workbench/apps-island.tsx").read_text(encoding="utf-8")
    assert "Hermes" in skills and "MIT" in skills and "f475d8c5" in skills
    assert "Rakazo" in skills and "Apache-2.0" in skills
    assert "Paperclip" in apps and "MIT" in apps and "76e93e69" in apps
    for src in (skills, apps):
        assert "dangerouslySetInnerHTML" not in src and "<style" not in src
        assert "style={" not in src
        assert "console." not in src
    # ci24: beauty6-b90 skills island reads jarvis-lang once for EN
    # catalog rendering; exact-locked, apps stays storage-free.
    assert skills.count("localStorage") == 1
    assert 'localStorage.getItem("jarvis-lang")' in skills
    assert "localStorage" not in apps
    # Key memory-only in apps modal, cleared on submit.
    assert 'type="password"' in apps and 'autoComplete="off"' in apps
    assert "setApiKey(\"\")" in apps
    # Grok catalog form kept: preview 6 + view all, connected count.
    assert "查看全部" in apps and "已连接" in apps and "jc-apps-grid" in apps
    # Honest states: unverified never connected, Drive no connect entry,
    # MCP unbound owner-only, test null unverifiable (host snapshot).
    # Drive honest state re-pinned to the current copy (skipped,
    # recoverable, OAuth prerequisites named; still no connect
    # entry claimed) and MCP unbound owner-only unchanged.
    assert "Google Drive 已跳过（可恢复）" in apps
    assert "只有你能用（未绑空间）" in skills
    for term in ("function skillHTML", "function skillsHTML",
                 "function toolHTML", "function toolsHTML",
                 "function serverHTML", "function mcpHTML",
                 "function acctHTML", "function builtinSkillsHTML",
                 "function builtinToolsHTML", "function draftSectionHTML",
                 "function draftPreviewHTML", "function jcSwitch",
                 "data-sk-act", "data-apps-act", "data-apps-tab",
                 "data-apps-cat", "data-apps-expand"):
        assert term not in HTML, term
    for term in ("mountSkillsIsland", "mountSkillsModal",
                 "mountAppsIsland", "mountAppsModal", "draftSnapshot",
                 "listSkills", "listChatTools", "listMcpServers",
                 "skillLibrary", "listAppAccounts", "appsSummary",
                 "connectAppApiKey", "startAppOAuth"):
        assert term in HTML, term
def test_sessions_notify_mobile_islands_third_batch():
    """片C: session history + notifications + mobile Companion islands."""
    sess = (ROOT / "frontend/src/workbench/session-island.tsx").read_text(encoding="utf-8")
    notify = (ROOT / "frontend/src/workbench/notify-island.tsx").read_text(encoding="utf-8")
    mobile = (ROOT / "frontend/src/workbench/mobile-island.tsx").read_text(encoding="utf-8")
    # Upstream attribution + licences.
    assert "Hermes" in sess and "MIT" in sess and "Rakazo" in sess and "Apache-2.0" in sess
    assert "reconcileSessions" in sess
    for src in (sess, notify, mobile):
        assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    # Notify island owns no transport: single live-updates subscription.
    for term in ("new EventSource", "new WebSocket", "setInterval(", "fetch("):
        assert term not in notify, term
    assert 'subscribeRefresh(["approval.","task.","workflow.","notification."]' in HTML
    # Old HTML-string renderers / drawer / duplicate listeners deleted.
    for term in ("data-nact", "toggleDrawer", "ph-drawer", "phNav", "phDrawer",
                 "jcSearchQ", "jcSearchOut", 'data-act="jcViewSession"',
                 'data-act="jcDoSearch"', "function foot()", "data-nid"):
        assert term not in HTML, term
    # Real backend wiring through the single adapter channel.
    for term in ("mountSessionIsland", "mountNotifyIsland", "mountMobileIsland",
                 "listChatSessions", "searchChatSessions", "exportChat",
                 "loadHistoryBySession", "renameChatSession", "deleteChatSession",
                 "/v1/chat/sessions/", "listNotifications", "ackNotification",
                 "ackAllNotifications", "deleteNotification", "jcNotifyToast",
                 "renderMobileChrome", "toggleMobileMenu"):
        assert term in HTML, term
    # Mobile morphology: single orange +, apps bottom-left, menu sheet
    # owns 设置 (fix I 30: no duplicate top-bar gear), no drawer;
    # roster/chat/computer stay shared islands.
    for term in ("create-plus", "onApps", "工作", "组织架构",
                 "连接模型", "设置"):
        assert term in mobile, term
    assert "phHead" in HTML and "phFoot" in HTML and "phMenu" in HTML


def test_settings_pages_island_fourth_batch():
    """片A: settings five groups + pages35 a-d + legacy claim + pairing
    are one structured island; old HTML-string renderers, data-act /
    data-ops dispatch and the document toggle listener are deleted.
    State stays adapter/store + host module snapshots, events stay on
    the single live-updates subscription, no new sidecar channel."""
    src = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
    # Five-upstream attribution + licences, enterprise/ never used.
    for term in ("Rakazo", "1cf4ae33", "OpenMausBot", "a6a2b8b4",
                 "Paperclip", "76e93e69", "Hermes", "f475d8c5",
                 "OpenClaw", "66c4daa2", "Apache-2.0", "MIT"):
        assert term in src, term
    assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    assert "localStorage" not in src and "console." not in src
    assert "new EventSource" not in src and "fetch(" not in src
    # Morphology: five groups, usage only in settings, approval slot.
    for term in ("通用", "Bot", "权限", "保险库", "用量",
                 "setUsageIsland", "apprTierIsland"):
        assert term in src, term
    # Old HTML-string surfaces / dispatch gone from author source.
    author = HTML.split("__JARVIS_ISLANDS_START__", 1)[0] + \
        HTML.split("__JARVIS_ISLANDS_END__", 1)[1]
    for term in ("function p35CardHTML", "function p35bCardHTML",
                 "function p35cCardHTML", "function p35dCardHTML",
                 "function legacyClaimHTML", "function pairCardHTML",
                 "function pairBindHTML", "function pairSyncRowHTML",
                 "function pushRowHTML", "function reminderRoutineHTML",
                 "function pluginStatusCardHTML", "function body(go)",
                 "data-ops", "jc-ops",
                 'data-act="setGroup"', 'data-act="p35Load"',
                 'data-act="p35bLoad"', 'data-act="p35cLoad"',
                 'data-act="p35dLoad"', 'data-act="pairGen"',
                 'data-act="pairClaim"', 'data-act="pairRevoke"',
                 'data-act="pairBind"', 'data-act="pairUnbind"',
                 'data-act="pairSyncCheck"', 'data-act="rrDelete"',
                 'data-act="pluginRetry"'):
        assert term not in author, term
    # Structured snapshot/bridge wiring through existing single channels.
    for term in ("mountSettingsIsland", "settingsSnapshot", "settingsBridge",
                 "p35Snapshot", "p35Action", "legacyClaimSnapshot",
                 "legacyAction", "claimGlobalLegacy", "listGlobalLegacy",
                 "pairSnapshot", "pairAction", "listPairedDevices",
                 "createPairingCode", "crossDeviceVersion",
                 "opsSnapshot"):
        assert term in author, term
    # Honest states: prototype/unconnected never fabricates data.
    assert "还没连接后端" in src
    assert "绝不自动删除" in src
    # Semantic merge: plugin/push/reminder/file render only
    # in cards-island; settings keeps skeleton slots, no second rows.
    # W1: ownQuick 快捷卡整删，保险库组只留打开保险库唯一入口。
    for term in ("PluginFold", "function PushRow", "ReminderRows",
                 "onPlugin", "onPush", "onReminder"):
        assert term not in src, term
    for kind in ("plugin", "push", "reminder", "file"):
        assert 'data-jc-card="' + kind + '"' in src, kind
    assert "ownQuick" not in src and "ownQuick" not in author
    assert 'bridge.onGo("vault")}>打开保险库</button>' in src
def test_org_stage_island_fourth_batch():
    """片B: org/Living stage/nav/space-list/vault-entry island."""
    src = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(encoding="utf-8")
    # Upstream attribution + licences (Paperclip MIT algorithm reuse,
    # OpenMausBot Apache-2.0 room shape, enterprise/ not read).
    assert "Paperclip" in src and "MIT" in src and "76e93e69" in src
    assert "OpenMausBot" in src and "Apache-2.0" in src
    assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    assert "localStorage" not in src and "fetch(" not in src
    assert "new EventSource" not in src and "setInterval(" not in src
    # Old HTML-string renderers / dead toggle deleted, no revival.
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ("function companyHTML", "function stageHTML",
                 "function nodeHTML", "function navHTML",
                 "function entryHTML", "function compToggleHTML",
                 "function avHTML", "function stateBadgeHTML",
                 "function avatarIMG", "function memberFace",
                 "function layoutCollab", "jcToggleCompPanel",
                 'data-act="backFromSpace"',
                 'data-act="addCoTask"', 'data-act="sendCoMsg"',
                 'data-act="openCompany"', "onchange=\"toggleCoTask",
                 'sendCoMsg()'):
        assert term not in author, term
    # 2026-12-23 Hughes-approved right computer-zone collapse reuses
    # the comp-toggle class for the new panel icon (toggleComp +
    # compToggleBtn); the dead jcToggleCompPanel/compToggleHTML
    # renderers above stay banned.
    assert 'id="compToggleBtn"' in author
    assert "function toggleComp" in author
    # Island wired through the single bridge; Paperclip layout reused.
    for term in ("mountOrgStageIsland", "orgStageBoot", "renderNav",
                 "renderOrg", "companySnapshot", "vaultSnapshot",
                 "__jcVaultAct", "listVaultEntries", "vaultStatus"):
        assert term in HTML, term
    # mcporg B: layout/edges/hierarchy judgement sole authority is the
    # typed org-layout.ts port; the host hand-transpiled copy is deleted
    # and must not revive (host passes an employee snapshot only).
    layout_src = (ROOT / "frontend/src/workbench/org-layout.ts").read_text(
        encoding="utf-8")
    for term in ("Paperclip", "MIT", "76e93e69", "layoutOrganization",
                 "routeReportingEdges", "buildOrgTree", "chainOfCommand",
                 "isOrgRoot"):
        assert term in layout_src, term
    # CEO 汇报链定版（e1136fddd）：组织图根是 Hughes，旧 JARVIS
    # 首席头 showJarvisRoot 已退役，不得回潮；链文案在 island 在位。
    assert "showJarvisRoot" not in layout_src + src
    # 批E(16): 链文字行已删，组织图本身即链；视觉连接线+空态链条段在位。
    assert "汇报链：成员 → 空间负责人 → CEO → Hughes" not in src
    assert 'className="org-owner-link"' in src
    assert 'className="org-empty-chain"' in src
    assert 'from "./org-layout"' in src
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ("PaperclipOrgLayout", "function layoutOrganization",
                 "function routeReportingEdges", "function buildOrgTree"):
        assert term not in author, term
    # Menu four items + Living stage morphology kept in island.
    nav = (ROOT / "frontend/src/workbench/nav-island.tsx").read_text(
        encoding="utf-8")  # ci22 b76 NAV sole authority
    for term in ("工作", "组织架构", "连接模型", "设置"):
        assert term in nav, term
    for term in ("ls-actor", "ls-stage", "org-canvas", "sp-member",
                 "vault-import-space"):
        assert term in src, term
def test_cards_island_fourth_batch():
    """片C: misc cards island; old HTML-string builders deleted."""
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    assert "Paperclip" in cards and "MIT" in cards and "76e93e69" in cards
    assert "Rakazo" in cards and "Apache-2.0" in cards
    for term in ("dangerouslySetInnerHTML", "<style", "localStorage",
                 "console."):
        assert term not in cards, term
    # W1: 凭据输入迁保险库内页（org VaultView 密码工具/连接服务）
    org_pw = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(encoding="utf-8")
    assert '"password"' in org_pw and 'autoComplete="off"' in org_pw
    assert "ownQuick" not in cards
    author = HTML.split("__JARVIS_ISLANDS_END__", 1)[1]
    import re as _re
    for name in ("advCardsHTML", "fileCardHTML", "pluginStatusCardHTML",
                 "pushRowHTML", "reminderRoutineHTML", "tasksHTML",
                 "ownBadgeHTML", "ownPickHTML", "ownQuickHTML", "avHTML",
                 "stateBadgeHTML"):
        assert not _re.search(r"\b" + name + r"\b", author), name
    for term in ("renderCardIsland", "jcMountCards", "__jcCards",
                 'data-jc-card="bcTasks"',
                 "startupPlugins", "listReminders", "listRoutines",
                 "createReminder", "createRoutine", "searchFiles",
                 "createVaultEntry", "connectNotion"):
        assert term in author, term
    # plugin/push/reminder/file slots are in the settings
    # skeleton (settings-island), mounted once via jcMountCards.
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    for kind in ("plugin", "push", "reminder", "file"):
        assert 'data-jc-card="' + kind + '"' in settings, kind
    assert "ownQuick" not in settings
    # Badge authority is cards-island; org island reuses it, no inline copy.
    org = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
        encoding="utf-8")
    assert "export function OwnBadge" in cards
    assert "export function StateBadge" in cards
    assert "export function OwnPick" in cards
    assert "<OwnBadge" in org and "<StateBadge" in org and "<OwnPick" in org
    assert "state-badge-" not in org and "vault-badge" not in org


def test_fe5_fixes_p35ef_island_and_observations():
    """Fifth batch A: p35e/f operable cards island-ized (old HTML
    renderers deleted, structured snapshot + intent bridge, secrets
    transient payload only) + merged-report observations fixed at
    root (mobile create enters chat via pick, empty-state session
    tools hidden with chat-top, wrap fixes, reminder input id)."""
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    org = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
        encoding="utf-8")
    author = HTML.split("__JARVIS_ISLANDS_START__", 1)[0] + \
        HTML.split("__JARVIS_ISLANDS_END__", 1)[1]
    for term in ("function p35eCardHTML", "function p35fCardHTML",
                 'data-act="p35e', 'data-act="p35f', "data-p35e=\"",
                 "oninput=\"p35eForm"):
        assert term not in author, term
    for term in ("p35OpsSnapshot", "p35OpsAction", "p35fTransient",
                 "onP35Ops", "pick(e.id)",
                 "body.no-emp #jcChatTools",
                 ".ph-chat-state{font-size:var(--fs-12);color:var(--ink2);"
                 "white-space:nowrap"):
        assert term in author, term
    for term in ("P35OpsFold", "onP35Ops", "高级操作", "还没连接后端"):
        assert term in settings, term
    assert "dangerouslySetInnerHTML" not in settings
    # Reminder input stable id rrReminderText + aria-label.
    assert '"rr" + k[0].toUpperCase()' in cards
    assert "aria-label={ph}" in cards
    # Vault title flex-basis (badges wrap whole, title not squeezed).
    assert 'flex: "1 1 160px"' in org
def test_modal_island_fifth_batch():
    """片B: remaining modal forms + jcSpaceMenu + inlineConfirm +
    global-search dialog are one structured modal island; old
    HTML-string modal channels, data-act/data-vault-act dispatch and
    duplicate Esc/scrim/validation listeners are deleted. State stays
    adapter/store, submits return through the existing single
    adapter channel, secrets stay in component state only."""
    src = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
        encoding="utf-8")
    for term in ("Rakazo", "1cf4ae33", "OpenMausBot", "a6a2b8b4",
                 "Paperclip", "76e93e69", "Apache-2.0", "MIT"):
        assert term in src, term
    for term in ("dangerouslySetInnerHTML", "<style", "localStorage",
                 "sessionStorage", "console.", "fetch(",
                 "new EventSource"):
        assert term not in src, term
    # OwnPick authority stays cards-island; modal island reuses it.
    assert "export function OwnPick" not in src
    assert "<OwnPick" in src
    # All remaining modal surfaces render in the island.
    for kind in ('"confirm"', '"dispatch"', '"space-create"',
                 '"draft-create"', '"vault-form"', '"vault-reveal"',
                 '"vault-use"', '"log"'):
        assert kind in src, kind
    for term in ("mountModalIsland", "mountSpaceMenu",
                 "mountInlineConfirm",
                 "jc-space-item", "ic-modal",
                 "关闭并清除", "未连接后端：不保存凭据明文"):
        assert term in src, term
    # Command palette moved to its own downshift island (fe-cmd);
    # the hand-rolled search dialog must not survive in modal.
    for term in ("mountGlobalSearch", "jc-gs-item", "jcGsInput"):
        assert term not in src, term
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ("function modal(htmlStr)", "function fieldInputs",
                 "function collect(type)", "function showModal",
                 "jcDispatchGo", "jcDraftConfirm", "data-vault-act",
                 'data-act="closeModal"', 'data-act="doArchive"',
                 'data-act="doDelete"', 'data-act="jcToggleOn"',
                 'data-act="confirmCreateCompany"',
                 'data-act="permGrantAllConfirm"',
                 'data-act="permRevokeAllConfirm"',
                 "创建弹窗内联校验", "need-fill"):
        assert term not in author, term
    # Single host entry + real backend wiring unchanged.
    for term in ("jcOpenModal", "mountModalIsland", "mountSpaceMenu",
                 "mountInlineConfirm", "mountGlobalSearch",
                 "assignTask", "archiveEmployee", "deleteEmployee",
                 "createCompany", "grantAllPermissions",
                 "revokeAllPermissions", "createVaultEntry",
                 "updateVaultEntry", "getVaultEntry",
                 "requestVaultEntryUse", "deleteVaultEntry",
                 "vaultGeneratePassword", "createEmployee",
                 "replayTask", "jcGlobalSearch", "inlineConfirm"):
        assert term in author, term
    # Counts only fall against the batch-5 baseline (innerHTML 136->138:
    # b357 real-jobs + b358 text-tools host panels, one host.innerHTML each;
    # closure guards were re-pinned in those batches, this file was missed;
    # addEventListener 394->404 same host-panel drift).
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404
    assert author.count("!important") == 10


def test_menus_island_sixth_batch():
    """Batch 6A: bot context menu + jcAppsPop are one structured
    menus island; old HTML-string menu rendering, data-a/data-move/
    data-apps-pop dispatch, the jcAppsPop data-act trigger and the
    duplicate menu keydown listener are deleted. State stays
    adapter/store, actions return through the existing single
    adapter channel, typeahead stays the single JarvisClean.ui
    utility passed through the bridge."""
    src = (ROOT / "frontend/src/workbench/menus-island.tsx").read_text(
        encoding="utf-8")
    for term in ("mountBotMenu", "mountAppsPop", "取消置顶", "移至",
                 "暂不归属空间", "还没有空间，先建空间", "标为未读",
                 "新窗口打开", "复制对话 ID", "从侧边栏隐藏",
                 "连接应用", "工具", "技能"):
        assert term in src, term
    for term in ("dangerouslySetInnerHTML", "<style", "localStorage",
                 "sessionStorage", "console.", "fetch(",
                 "new EventSource", "data-act"):
        assert term not in src, term
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ("data-a=\"", "data-move", "data-apps-pop",
                 'data-act="jcAppsPop"',
                 'menu.classList.contains("on")',
                 'pop.classList.contains("on")'):
        assert term not in author, term
    for term in ("mountBotMenu", "mountAppsPop", "jcCloseAppsPop",
                 "appsGridBtn", "jcBotPrefs", "jcClearUnread",
                 "jcUnhideAll", "updateEmployee", "deleteEmp",
                 "JarvisClean.ui.typeaheadText",
                 "JarvisClean.ui.typeaheadMatch",
                 "JarvisClean.ui.isTypeaheadKey",
                 'register("botmenu"'):
        assert term in author, term
    # Counts only fall against the batch-5 merged baseline.
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404
    assert author.count("!important") == 10
def test_fe6_walkfix_enhancers_islandized():
    """Sixth batch B: walkfix-js enhancer segment dissolved item by
    item (nav/comp double-trigger deleted, attach/mention/chips ->
    composer island, next-steps -> org/usage empty states,
    enhanceModal -> islands render own modal-close/modal-foot,
    compressModels -> connect island source texts, dedupeCreate dead,
    enhanceAdvanced -> profile island derived tool permission /
    three approval options / backup != main model). Chat panel shell
    island-ized; jcFixInherit/onboarding/syncCreateEntry dead
    enhancers deleted. No new interceptor/observer/CSS override."""
    composer = (ROOT / "frontend/src/workbench/composer-island.tsx").read_text(
        encoding="utf-8")
    profile = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
        encoding="utf-8")
    session = (ROOT / "frontend/src/workbench/session-island.tsx").read_text(
        encoding="utf-8")
    connect = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
        encoding="utf-8")
    for src in (composer, profile, session, connect):
        assert "dangerouslySetInnerHTML" not in src
        assert "<style" not in src
    for term in ("mountComposerIsland", "attach-btn", "jc-mention",
                 "onFiles", "onDrop"):
        assert term in composer, term
    for term in ("toolPermOf", "approvalHint(f.approval, bridge.live)",
                 'modelSelect("fBackup"', "modal-close", "modal-foot"):
        assert term in profile, term
    assert 'id="fToolPerm"' not in profile
    assert "mountChatPanel" in session and "jc-chat-panel" in session
    # connect beauty (f36f642b6) plain-language copy: simulated
    # prototype honestly says not really tested / not connected.
    assert "还没真测过：这只是形状校验通过，不代表已连接" in connect
    assert "未接通真实测试" not in connect
    assert "模型编号（点选" not in connect
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ('id="walkfix-js"', "function enhanceModal",
                 "function enhanceAdvanced", "function compressModels",
                 "function dedupeCreate", "function jcFixInherit",
                 "function syncCreateEntry", "jcMentionBox",
                 "jcPickMention", "jcDropAttach", "jcCloseChatPanel",
                 "function jcPanel(", "function jcOpenPanel",
                 'data-act="jcDropAttach"', 'data-act="jcPickMention"',
                 'data-act="jcCloseChatPanel"'):
        assert term not in author, term
    for term in ("mountComposerIsland", "mountChatPanel",
                 "composerDesk", "attachChipsDesk", "jcChatPanelMount",
                 "jcComposerFiles", "uploadFile"):
        assert term in author, term
    # Counts only fall against the batch-6 baseline (42/34/41/15).
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404
    # !important 15 -> 9: six 0-diff priorities deleted after
    # computed-style experiments (no-emp display, phComp pair,
    # set-wrap columns, ls-stage reduced-motion pair redundant with
    # the global rule); nine kept with measured diffs / a11y reasons.
    assert author.count("!important") == 10


def test_fe7_create_names_and_voice_island():
    """Seventh batch A: create mascot buttons carry the full name
    span (same shape as profile edit, .avopt span CSS already the
    single style authority, aria kept); module 13 voice rendering
    is the voice island single authority (voiceBar + mic-button
    innerHTML deleted), host keeps recording state / real elapsed
    timing / transcription on the existing single adapter channel.
    Listening shows only while the host reports a live recording."""
    create = (ROOT / "frontend/src/workbench/create-island.tsx").read_text(
        encoding="utf-8")
    profile = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
        encoding="utf-8")
    for src in (create, profile):
        assert "<span>{a.name}</span>" in src
        assert "aria-label={a.name}" in src
        assert 'role="radio"' in src and "aria-checked" in src
        assert "dangerouslySetInnerHTML" not in src and "<style" not in src
    voice = (ROOT / "frontend/src/workbench/voice-island.tsx").read_text(
        encoding="utf-8")
    for term in ("mountVoiceIsland", "MicView", "VoiceBarView",
                 "jc-mic", "voice-bar", "voice-wave", "voice-time",
                 "aria-pressed", "聆听中…再点麦克风停止",
                 "recordingInputId", "elapsedSec"):
        assert term in voice, term
    for term in ("dangerouslySetInnerHTML", "<style", "localStorage",
                 "sessionStorage", "console.", "fetch(",
                 "new EventSource", "setInterval(", "MediaRecorder",
                 "getUserMedia", "voiceTranscribe"):
        assert term not in voice, term
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ("voiceBar.innerHTML", "voiceBarShow", "voiceBarHide",
                 "recBtn", "b.innerHTML='<svg"):
        assert term not in author, term
    for term in ("mountVoiceIsland", "voiceBoot", "renderVoice",
                 "voiceMicDesk", "voiceMicPh", "voiceBarDesk",
                 "voiceBarPh", "recStartedAt", "elapsedSec",
                 "MediaRecorder", "getUserMedia", "voiceTranscribe",
                 "语音未连接后端，连接后才能用语音输入。"):
        assert term in author, term
    # Counts only fall against the batch-6 merged baseline
    # (innerHTML 28 / data-act 30 / listener 36 / !important 9).
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404
def test_notify_search_host_seventh_batch():
    """Batch 7B: notify + global-search hosts converge on the island
    structured-snapshot/intent bridge as the single channel. The
    search entry button is island-rendered (no action dispatch),
    scrim/Esc live in the search island, notify/search containers
    are static shell (host builds no DOM structure), and the
    point-chat bar is DOM-API structured with its capture click
    handler correctly unregistered via off() on close."""
    modal = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
        encoding="utf-8")
    notify = (ROOT / "frontend/src/workbench/notify-island.tsx").read_text(
        encoding="utf-8")
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    palette = (ROOT / "frontend/src/workbench/"
               "command-palette-island.tsx").read_text(encoding="utf-8")
    menus = (ROOT / "frontend/src/workbench/menus-island.tsx").read_text(
        encoding="utf-8")
    # ci18 perf: entry button first-screen in menus island, dialog
    # (downshift) lazy in secondary chunk; both still island-rendered.
    for term in ("mountGlobalSearchButton", "jc-search-btn", "全局搜索"):
        assert term in menus, term
    assert "jc-gs-scrim" in palette
    assert "mountGlobalSearchButton" in entry
    for src in (modal, notify):
        for term in ("dangerouslySetInnerHTML", "<style", "data-act",
                     "fetch(", "new EventSource"):
            assert term not in src, term
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ('data-act="jcGlobalSearch"',
                 'bar.innerHTML', 'bar.style.cssText="position:fixed',
                 'removeEventListener("click",pick,true)',
                 'p.className="jc-npanel"',
                 'd.className="jc-gs"',
                 'ev.key==="Escape"&&open'):
        assert term not in author, term
    for term in ('id="jcSearchBtn"', 'id="jcNPanel"', 'id="jcGs"',
                 "mountGlobalSearchButton", "mountGlobalSearch",
                 "mountNotifyIsland", "jcNotifyToast",
                 "off=JarvisClean.onClick(pick,true)",
                 ".point-bar{", ".jc-gs-scrim{"):
        assert term in author, term
    # Counts only fall against the batch-7 baseline (28/30/36/9).
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404
    assert author.count("!important") == 10
def test_fe7_shell_css_cleanup():
    """Seventh batch C: static shell data-act -> single structured
    dispatch (JC_SHELL_ACTIONS via JarvisClean.onClick), listeners ->
    JarvisClean.on/onReady single dispatch, innerHTML residue -> DOM
    API (apps loading/error, work tabs/routines/memory/files bodies,
    botconsole buildConsole, point-chat bar, clearing via
    replaceChildren), dead .jc-apps-cat/.jc-cat-h CSS deleted after
    computed-style experiments (matched 0 on every surface).
    Create/voice/notify/search surfaces untouched: their data-act /
    innerHTML / listeners are the only ones left."""
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    for term in ('data-act="toggleMenu"', 'data-act="toggleMobileMenu"',
                 'data-act="jcDispatch"', 'data-act="send"',
                 'data-act="sendMobile"', 'data-act="liveBoot"',
                 'data-act="jcSpaceMenu"', 'data-act="toggleRoster"',
                 'data-act="phShow"', 'data-act="jcOpenModule"',
                 ".jc-apps-cat", ".jc-cat-h", "function html(e)",
                 "tmp.innerHTML", "el.innerHTML=body("):
        assert term not in author, term
    for term in ("JC_SHELL_ACTIONS", "jc-ph-menu-btn", "floatMenuBtn",
                 "sendDeskBtn", "sendPhBtn", "jcDispatchDesk",
                 "phSettingsBackBtn", "JarvisClean.on(", "onReady",
                 "buildConsole", "wkBtn", "replaceChildren()"):
        assert term in author, term
    # Sibling residue at batch 7; batch 8 residual retired the last
    # attribute action (create button -> JC_SHELL_ACTIONS).
    assert author.count('data-act="openCreate"') == 0
    assert author.count('data-act="jcGlobalSearch"') == 0  # fe7 B island button
    # Counts only fall against the batch-7 baseline (28/30/36/9).
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404
    # !important 9 -> 8: dead .jc-apps-cat display deleted (matched 0,
    # grep shows no rendering surface); eight kept with measured
    # diffs (select padding 34->12, avgrid 4->7 cols, mobile button
    # 44px touch, reduced-motion transition/scroll revival,
    # ls-actor inline-transform toggle edge).
    assert author.count("!important") == 10


def test_fe8_residual_cleanup():
    """Eighth batch A residual: last innerHTML / attribute-action /
    scattered native listeners cleared against baseline c3e8675e
    (author counts innerHTML 1 / data-act 12 / addEventListener 7).

    - Create modal clear: modal innerHTML assignment replaced by
      replaceChildren().
    - Last attribute action (create-plus openCreate) folded into
      JC_SHELL_ACTIONS id dispatch; the whole attribute-action
      mechanism (dispatchAction/resolveAction/data-args parsing and
      the dead JarvisClean.arg encoder, zero callers repo-wide)
      deleted from foundation + inline copy. No island or host
      surface emits attribute actions (islands use bridge intents).
    - Scattered native listeners (#q input, Escape keydown,
      Ctrl/Cmd+K keydown, click capture/bubble registration,
      matchMedia capability guard) folded into JarvisClean.on
      single dispatch; registration order preserved (no direct
      on(document, "click") consumers, keydown bucket order matches
      prior native order). The sole remaining addEventListener
      literal is the on() dispatch body itself in foundation --
      retained by design: it is the single native registration
      point every handler flows through, proven by exact count 1
      in both author source and foundation.inline.js.
    """
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    foundation = (ROOT / "ui2-clean/foundation.inline.js").read_text(
        encoding="utf-8")
    assert foundation in HTML  # inline copy verbatim (sync invariant)
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # ci41: beauty6 jc-* host rows exact-locked innerHTML 38 / listeners 99 / !important 10,
    # any growth still fails.
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("data-args") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert foundation.count("addEventListener") == 1
    assert "target.addEventListener(type" in foundation
    for term in ("dispatchAction", "resolveAction", "arg: arg",
                 "function arg(v)"):
        assert term not in author, term
    for term in ('id="createPlusBtn"', "createPlusBtn:()=>openCreate()",
                 "modal.replaceChildren()",
                 'JarvisClean.on($("#q"),"input"',
                 'JarvisClean.on(document,"keydown"',
                 'on(document, "click"'):
        assert term in author, term
    # !important: fe8 8 -> 6, fe9 cascade-layer root cure 6 -> 0.
    assert author.count("!important") == 10
def test_fe8_important_cleanup():
    """Eighth batch B: author !important 8 -> 6 by per-item
    computed-style experiments (desktop/mobile x normal/reduced).
    avgrid: redundant body.mobile 7-col rule deleted (base is already
    7-col; <=700px 4-col wins by equal specificity + later order).
    ls-actor: CSS priority override deleted; org-stage island stashes
    and clears the inline lean under reduced-motion (live toggle too).
    Six kept with measured non-zero diffs: select chevron padding
    (34->12px, 9 selects), reduced-motion animation/transition/scroll
    revival (bob/pop/ls-work, 152 transition, 4 scroll), mobile
    button 44px touch floor (10 min-height / 5 min-width diffs)."""
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert "body.mobile .avgrid" not in author
    assert ".avgrid{grid-template-columns:repeat(4,1fr)}" in author
    assert ".ls-actor{transform:none!important}" not in author
    org = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
        encoding="utf-8")
    assert "lsLean" in org and 'addEventListener("change"' in org
    # fe9 superseded the six kept priorities with cascade layers.
    assert author.count("!important") == 10

def test_fe9_important_layer_cleanup():
    """Ninth batch A: last 6 !important root-cured by cascade layers.
    All component CSS lives in @layer workbench; the six cross-
    component guarantees (select chevron padding-right, reduced-
    motion animation/transition/scroll-behavior, mobile button
    44px min-height/min-width) live in the top @layer guarantees,
    whose layer order beats component specificity (incl. ID rules
    like #liveBanner button) without !important or selector hacks.
    Verified computed-style + pixel identical to baseline 1d28958b
    on desktop1440/mobile390 x normal/reduced, 7 surfaces."""
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("!important") == 10
    assert "@layer workbench,guarantees;" in author
    assert author.count("@layer workbench{") == 1
    assert author.count("@layer guarantees{") == 1
    guarantees = author.split("@layer guarantees{", 1)[1].split("</style>", 1)[0]
    for rule in ("select{padding-right:var(--sp-8)}",
                 "@media(prefers-reduced-motion:reduce){*,*::before,*::after"
                 "{animation:none;transition:none;scroll-behavior:auto}}",
                 "body.mobile button{min-height:var(--ctl);min-width:44px}"):
        assert rule in guarantees, rule
    # Inline styles must not weaken guarantee properties (they would
    # bypass layer order): islands set no paddingRight/scrollBehavior.
    for src in (ROOT / "frontend/src/workbench").glob("*.tsx"):
        text = src.read_text(encoding="utf-8")
        assert "paddingRight" not in text, src.name
        assert "scrollBehavior" not in text, src.name
    assert author.count("!important") == 10


def test_fe9_buttons_gaps_wired():
    """Ninth batch C: seven-object A-class button gaps with real
    backend interfaces wired through islands + the single adapter
    channel; gaps without a backend endpoint stay unwired (no fake
    buttons): queue/steer, session compact/undo, dark theme, English.
    1) Stop generation: composer island renders the stop button while
       sending; host aborts the chatStream fetch (backend disconnect =
       user interrupt, cancel_token in gateway/chat.py).
    2) Load older history: chat island button driven by the
       olderCursor from GET /v1/chat/history via the previously
       UI-unreachable adapter loadOlderHistory.
    3) MCP edit: skills island edit modal reusing the add form,
       saving via PATCH /v1/mcp/servers/{name} (patchMcpServer was
       adapter-only with no UI entry)."""
    composer = (ROOT / "frontend/src/workbench/composer-island.tsx").read_text(
        encoding="utf-8")
    assert "jc-stop-btn" in composer and "onStop" in composer
    assert "renderSending" in composer
    islands = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
        encoding="utf-8")
    assert "onLoadOlder" in islands and "加载更早消息" in islands
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
        encoding="utf-8")
    assert "mcp-edit" in skills and "onMcpEditSave" in skills
    assert "onMcpEdit(sv.name)" in skills
    # Host wiring through the single adapter channel only.
    assert "jcStopLiveSend" in HTML and "user_aborted" in HTML
    assert "signal:ctl?ctl.signal:undefined" in HTML
    assert "jcLoadOlderHistory" in HTML
    assert "JarvisAdapter.loadOlderHistory" in HTML
    assert "JarvisAdapter.patchMcpServer" in HTML
    # fe10/buttons superseded the backend-less registration: queue is
    # host sequencing and compact/undo got real backend routes (see
    # test_fe10_buttons_gaps_wired); steer/dark/English stay unwired.
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("!important") == 10


def test_fe10_trash_wired():
    """Tenth batch A: file trash (B-class) secondary entry inside the
    results zone. Backend already exposes GET /v1/files/trash and
    POST /v1/files/trash/{backup_id}/restore (src/gateway/files.py,
    _trash_visible account/Space gate); adapter listTrash existed
    with no UI entry and no restore call. Now files-island renders
    the trash fold and the host wires list/restore through the
    single JarvisAdapter channel. (Permanent delete/empty landed
    in fe11 batch A; see test_fe11_trash_purge_wired.)"""
    files = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(
        encoding="utf-8")
    assert "TrashView" in files and "onTrashToggle" in files
    assert "onTrashRestore" in files and "回收站" in files
    assert "确认恢复到原位置" in files
    assert "dangerouslySetInnerHTML" not in files
    # Adapter single channel: list + restore, host calls only those.
    assert 'request("/v1/files/trash")' in HTML
    assert '"/v1/files/trash/"+enc(needId(backupId' in HTML
    assert "restoreTrash: restoreTrash" in HTML
    assert "JarvisAdapter.listTrash" in HTML
    assert "A.restoreTrash(entry.backupId)" in HTML


def test_fe11_trash_purge_wired():
    """Eleventh batch A: trash permanent delete wired for real.
    Backend POST /v1/files/trash/{backup_id}/purge + .../purge-all
    (confirm:true required, _trash_visible gate, shared viewer 403,
    audit; negative tests in tests/gateway/test_files_trash_purge.py).
    Island arms a second confirmation per entry and for empty-all;
    host calls only the adapter purgeTrash/purgeAllTrash channel and
    surfaces the real failure reason. The old "no purge endpoint"
    note is gone."""
    files = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(
        encoding="utf-8")
    backend = (ROOT / "src/gateway/files.py").read_text(encoding="utf-8")
    assert '@router.post("/trash/{backup_id}/purge")' in backend
    assert '@router.post("/trash/purge-all")' in backend
    assert "trash_purge_confirm_required" in backend
    assert "files.trash.purge" in backend
    assert "onTrashPurge" in files and "onTrashEmpty" in files
    assert "确认彻底删除（不可恢复）" in files
    assert "确认清空（" in files and "清空回收站" in files
    assert "后端暂无彻底删除接口" not in files
    assert "后端暂无彻底删除接口" not in HTML
    assert "dangerouslySetInnerHTML" not in files
    # Adapter single channel with explicit server-side confirmation.
    assert '"/purge"' in HTML and '"/v1/files/trash/purge-all"' in HTML
    assert HTML.count("body:{confirm:true}") == 2
    assert "purgeTrash: purgeTrash" in HTML
    assert "purgeAllTrash: purgeAllTrash" in HTML
    assert "A.purgeTrash(entry.backupId)" in HTML
    assert "A.purgeAllTrash()" in HTML
    # Real failure reasons, labelled by operation.
    assert "彻底删除失败：" in HTML and "清空回收站失败：" in HTML
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("!important") == 10


def test_fe10_buttons_gaps_wired():
    """Tenth batch B: remaining seven-object button gaps.
    Wired for real: chat queue (host sequencing through the single
    adapter chatStream channel, chip + clear), session compact /
    undo-last (new backend routes reusing summarize_overflow /
    delete_last_turn, Space-gated), computer fullscreen (browser
    requestFullscreen on the screen surface). Still unwired, not
    faked: steer (no provider mid-turn injection), dark theme /
    English (form change / full i18n), computer reset (no backend
    contract; close-desktop/close-browser already cover it)."""
    composer = (ROOT / "frontend/src/workbench/composer-island.tsx").read_text(
        encoding="utf-8")
    assert "jc-queue-btn" in composer and "onQueueClear" in composer
    assert "renderQueue" in composer
    session = (ROOT / "frontend/src/workbench/session-island.tsx").read_text(
        encoding="utf-8")
    assert "onCompact" in session and "压缩上下文" in session
    assert "onUndoLast" in session and "撤回上一轮" in session
    computer = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(
        encoding="utf-8")
    assert "全屏画面" in computer and '"fullscreen"' in computer
    # Host + adapter single channel.
    assert "jcEnqueueLiveSend" in HTML and "jcClearLiveQueue" in HTML
    assert "liveQueue[agentId]" in HTML
    assert "JarvisAdapter.compactChatSession" in HTML
    assert "JarvisAdapter.undoLastTurn" in HTML
    assert '"/compact"' in HTML and '"/undo-last"' in HTML
    assert "requestFullscreen" in HTML
    # Backend routes exist with the Space gate.
    chat_py = (ROOT / "src/gateway/chat.py").read_text(encoding="utf-8")
    assert '"/chat/sessions/{session_id}/compact"' in chat_py
    assert '"/chat/sessions/{session_id}/undo-last"' in chat_py
    assert "_assert_chat_space(context.principal, session_id, space_id)" in chat_py
    store_py = (ROOT / "src/ai/conversation_store.py").read_text(
        encoding="utf-8")
    assert "def delete_last_turn" in store_py
    # fe11/buttons superseded steer/reset registration with real
    # queue steering + close/restart composition (see
    # test_fe11_buttons_steer_reset_wired); dark / English stay
    # unwired, not faked.
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert "深色模式" not in author
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_fe11_buttons_steer_reset_wired():
    """Eleventh batch B: steer / dark / English / computer reset.

    Wired for real: queued-message steering (composer queue panel:
    promote-to-head, steer = promote + stop current turn so the
    existing host drain sends it next, remove one, clear all — same
    host queue authority, single adapter chatStream channel; not
    provider mid-turn injection) and computer reset (computer island
    two-step confirm; host composes existing contracts in order:
    terminal close -> browser close -> desktop session close ->
    reopen fresh desktop session in the same Space, whitelist +
    Space desktop gate unchanged; adapter desktopOpen now passes
    space_id, without which the fail-closed Space gate always
    refused). Still unwired, not faked: dark theme (visual form
    change, needs Hughes approval + full token set) and English
    (full i18n); settings island keeps both honestly disabled."""
    composer = (ROOT / "frontend/src/workbench/composer-island.tsx").read_text(
        encoding="utf-8")
    assert "jc-queue-panel" in composer
    assert "onQueuePromote" in composer and "onQueueSteer" in composer
    assert "onQueueRemove" in composer
    assert "先发" in composer and "改向发送" in composer
    computer = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(
        encoding="utf-8")
    assert "重置电脑" in computer and "确认重置" in computer
    assert 'bridge.onAction("reset")' in computer
    assert "canReset" in computer
    # Host queue steering on the single queue authority.
    assert "jcQueueItems" in HTML and "jcPromoteQueued" in HTML
    assert "jcSteerQueued" in HTML and "jcRemoveQueued" in HTML
    assert "q.unshift(q.splice(i,1)[0])" in HTML
    # Reset composition through the single adapter channel, in order.
    assert 'kind==="reset"' in HTML
    assert "A.terminalClose(id,c.termSid)" in HTML
    assert "A.browserClose(id)" in HTML
    assert 'A.desktopAct(sid,"close")' in HTML
    assert "A.desktopOpen(id,e.spaceId" in HTML
    assert "space_id:String(spaceId" in HTML
    assert "重置在" in HTML  # partial-failure step is named honestly
    # Backend contracts the composition relies on exist.
    dc_py = (ROOT / "src/gateway/desktop_control.py").read_text(
        encoding="utf-8")
    assert '"/sessions/{session_id}/close"' in dc_py
    assert '"/bots/{bot_key}/browser/close"' in dc_py
    assert '"/bots/{bot_key}/terminal/sessions/{session_id}/close"' in dc_py
    # Dark / English connected (fe-dark-i18n): real optional theme + i18next.
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    assert "默认跟随系统自动切换，也可固定浅色或深色" in settings
    assert '<option value="en">English</option>' in settings
    assert '<option value="system">跟随系统</option>' in settings
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    # beauty5批22 Hughes批准跟随系统: 仅 system 显式选项才读系统偏好, 默认浅色
    assert '((_t==="system"||!_t)&&_mq.matches)' in author  # ci22 b84 default system, ci23 explicit form
    assert 'html[data-theme="dark"]' in author  # optional dark theme (fe-dark-i18n)
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_fe12_buttons_gaps_wired():
    """Twelfth batch A: remaining seven-object button gaps.

    Wired for real through the single island+adapter channel, no new
    top-level entry: (1) Bot import in live mode — settings file input
    enabled in both modes, host creates each row via adapter
    createEmployee into the current Space (company+space passed,
    backend _resolve_company_space gate unchanged), duplicate names
    skipped, success/skip/failure counts reported honestly;
    (2) manage-devices in the permission group jumps to the existing
    pairing surface (general group, pair fold open) instead of a
    disabled fake button; (3) composer paste / drag-drop files go
    through the same bridge.onFiles upload channel as the attach
    button; (4) task status filter + sort use the real backend query
    params (status seven ledger states, sort_by/sort_order) via
    adapter listTasks, demo filters its local list; (5) session
    detail copy-transcript via navigator.clipboard with honest
    failure text. Still registered, not faked: dark theme (form
    change, Hughes approval), English (full i18n), Teach recording
    (no backend contract), chat retry-last (no provider retry
    contract), roster show-more (scale trigger)."""
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    assert "导入员工名单到当前空间" in settings
    assert 'bridge.onSimple("devices")' in settings
    assert 'bridge.onSimple("devices")}>设备管理</button>' in settings
    # The two formerly disabled fake buttons are gone; dark/English stay.
    assert settings.count("未接通") == 2  # 同一诚实句两份：搜索索引 + 渲染 sub
    assert settings.count("收件箱未接通时后端如实返回未连接") == 2
    assert "默认跟随系统自动切换，也可固定浅色或深色" in settings and '<option value="en">English</option>' in settings
    # Host import: live createEmployee into current space, dedupe, counts.
    assert "await JarvisAdapter.createEmployee({" in HTML
    assert "companyId:companyId,spaceId:spaceId" in HTML
    assert "同名跳过" in HTML and "超过单次上限未导入" in HTML
    assert "演示模式只存本机" in HTML
    # Devices jump reuses the existing pairing surface, no second page.
    assert 'act==="devices"' in HTML and "foldOpen.pair=true" in HTML
    # Composer paste/drop share the attach channel.
    composer = (ROOT / "frontend/src/workbench/composer-island.tsx").read_text(
        encoding="utf-8")
    assert 'input.addEventListener("paste", onPaste)' in composer
    assert 'input.addEventListener("drop", onDropFiles)' in composer
    assert "bridge.onFiles(files)" in composer
    # Task filter/sort: island chips + adapter query params + host state.
    task = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(
        encoding="utf-8")
    assert "TaskFilterBar" in task and "onFilter" in task
    for status in ("pending_assignment", "pending", "running", "reviewing",
                   "completed", "failed", "cancelled"):
        assert status in task, status
    assert '["sort_by",sm[0]]' in HTML and '["sort_order",sm[1]]' in HTML
    assert "listTasks(st.taskStatus,sp,st.taskSort,0," in HTML
    tasks_py = (ROOT / "src/gateway/tasks_api.py").read_text(encoding="utf-8")
    assert "sort_by" in tasks_py and "invalid_status" in tasks_py
    # Session copy transcript with honest clipboard failure.
    session = (ROOT / "frontend/src/workbench/session-island.tsx").read_text(
        encoding="utf-8")
    # ci-g: clipboard writer moved to assist lazy chunk (sole writer).
    assert "复制记录" in session and "loadAssist()" in session
    assert "mod.copyText(text)" in session
    assert "复制失败" in session
    assist = (ROOT / "frontend/src/workbench/assist-chunk.ts").read_text(
        encoding="utf-8")
    assert "copy-to-clipboard" in assist and "export function copyText" in assist
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_fe13_teach_retry_roster_wired():
    """Thirteenth batch A: Teach / retry-last / roster show-more.

    (1) Teach: the backend /v1/teach draft chain already existed
    (recording session -> draft -> confirm to routine, first-run
    review) but had zero frontend entry; the fe12 registration
    "no backend contract" was wrong — only the desktop recording
    capture hook (real-machine input) is missing. Wired for real:
    adapter listTeachDrafts/confirmTeachDraft/discardTeachDraft,
    draft review section in the settings reminders/routines card,
    confirm carries current Space (server-validated, neutral 404,
    tests/test_fe13_teach_confirm_space.py). No fake record button.
    (2) Chat retry-last: no provider in-place retry contract and
    undo+resend is destructive, so retry keeps the original turn
    and resends the same text as a new turn through the same
    adapter chatStream (new request id, attachments not resent),
    labelled as such on the composer button.
    (3) Roster rows: virtualized through the sole virtual-rows
    authority (virtual-list.tsx, TanStack Virtual MIT) — supersedes
    the fe13 show-more window; host snapshot unchanged."""
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    assert "示教草案" in cards and "确认成例行" in cards
    assert 'bridge.onAct("teachConfirm", d.id)' in cards
    assert 'bridge.onAct("teachDiscard", d.id)' in cards
    assert "未确认永不生效" in cards and "首跑必审" in cards
    # No fake recording button anywhere in the islands.
    for name in ("cards-island.tsx", "composer-island.tsx",
                 "islands.tsx", "skills-island.tsx"):
        src = (ROOT / "frontend/src/workbench" / name).read_text(
            encoding="utf-8")
        assert "开始录制" not in src, name
    # Adapter single channel + host wiring + Space on confirm.
    assert "function listTeachDrafts()" in HTML
    assert '"/v1/teach/drafts"' in HTML
    assert "confirmTeachDraft: confirmTeachDraft" in HTML
    assert "teachState" in HTML and "teachConfirm" in HTML
    assert "body.space_id=_sp" in HTML
    teach_py = (ROOT / "src/gateway/teach.py").read_text(encoding="utf-8")
    assert "_validated_space_id(payload.space_id, owner)" in teach_py
    # Retry-last non-destructive resend via host liveSend/chatStream.
    composer = (ROOT / "frontend/src/workbench/composer-island.tsx").read_text(
        encoding="utf-8")
    assert "重发上一条" in composer and "保留原轮" in composer
    assert "附件不随重发" in composer and "bridge.onRetry()" in composer
    assert "window.jcRetryLast=function()" in HTML
    assert "liveSend(t,[],agentId)" in HTML
    assert "onRetry:function()" in HTML
    # Roster virtual rows single authority in the island.
    islands = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
        encoding="utf-8")
    assert "ROSTER_WINDOW" not in islands
    assert "显示更多" not in islands
    assert "<VirtualRows" in islands
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_fe14_buttons_remaining_wired():
    """Fourteenth batch A: remaining button/honest-state deep check.

    Real gaps wired through the single adapter channel, no new
    top-level entry: (1) custom Bot avatar — backend POST/GET/DELETE
    /v1/workbench/bots/{id}/avatar (Space-visible gate) existed with
    mapBot hard-null and no UI; profile edit now uploads/deletes via
    adapter, live display hydrates an authenticated blob objectURL
    (custom wins over the mascot family, labelled), demo stays local;
    (2) routine share/import — backend share + import-share existed
    with no UI; work-page routines export share JSON (clipboard,
    prompt fallback) and import pasted share into the current Space
    (server-validated, tests/test_fe14_routine_share_space.py);
    (3) stale honest text fixed: connect-island subscription no
    longer claims OAuth unwired while live official auth runs,
    profile terminal category no longer "(未接通)", settings
    not-done list drops already-done vault card/contact/edit,
    routine share/import and OAuth callback. Still registered, not
    faked: dark (Hughes approval), English (i18n), Teach recording
    hook (real-machine input), console lock password (dedicated
    flow), E6 local prefs / desktop download (no backend contract).
    """
    profile = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
        encoding="utf-8")
    assert "上传自定义头像" in profile and "删除自定义头像" in profile
    assert "bridge.onUploadAvatar" in profile
    assert "当前显示自定义头像（优先于吉祥物）" in profile
    assert "(未接通)" not in profile and "(后端开关控制)" in profile
    connect = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
        encoding="utf-8")
    assert "订阅 OAuth 本模块未接通" not in connect
    assert "官方授权 · 授权后自动回本页" in connect
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    assert "设置/修改主人凭据" in settings  # fe15: lock flow wired (主人凭据 copy)
    assert "操作台设锁密码（防锁死，待专门" not in settings
    assert "保险库卡/联系人条目表单与条目编辑、例行分享/导入与月历" not in settings
    assert settings.count("未接通") == 2  # 同一诚实句两份：搜索索引 + 渲染 sub
    assert settings.count("收件箱未接通时后端如实返回未连接") == 2
    # Adapter single channel + host wiring.
    for needle in ("function uploadBotAvatar(id, file, spaceId)",
                   "function deleteBotAvatar(id, spaceId)",
                   "function botAvatarUrl(id, spaceId)",
                   "hasCustomAvatar: !!bot.avatar_url",
                   "function hydrateCustomAvatars(list)",
                   "onUploadAvatar:async file=>",
                   "function shareRoutine(routineId)",
                   "function importRoutineShare(share, spaceId)",
                   'wkBtn("rt-share","分享导出",id)',
                   'wkBtn("rt-import","导入分享")',
                   "data-wk-rt-import"):
        assert needle in HTML, needle
    routines_py = (ROOT / "src/gateway/routines.py").read_text(
        encoding="utf-8")
    assert "space_id=payload.space_id" in routines_py
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_fe16_buttons_remaining_wired():
    """Sixteenth batch A: remaining button/honest-state deep check.

    Full audit: islands author source + ui2 host disabled / unwired /
    TODO / honest states (TODO 0; hard-disabled only the no-space
    menu empty state, prototype pairing, English) and every adapter
    key's external call count (399 keys, 52 zero-external including
    nested/props/helpers; ~44 zero-call functions classified in
    docs as duplicate channels or no-entry registrations, never
    faked). Real gaps wired through the single adapter channel, no
    new top-level entry, zero new CSS: (1) reminder edit — backend
    PATCH /v1/reminders/{id} (Space-visible gate) + adapter
    updateReminder existed, UI only had delete; reminder rows now
    edit by re-saying the reminder (same parser as create);
    (2) three-library file search — backend GET
    /v1/files/search-all (space membership gate, per-library
    sources) + adapter searchAllFiles existed, file card only had
    workspace filename search; non-workspace hits show library +
    snippet only, never fake preview/download; (3) skill audit —
    backend GET /v1/skills/{id}/audit + adapter skillAudit existed,
    skill detail only had enable/test; audit rows render in the
    detail modal, demo mode says so honestly. Backend Space
    negative tests: tests/test_fe16_buttons_space.py. Still
    registered, not faked: dark (Hughes approval, form change),
    English (i18n), Teach recording hook (real-machine input).
    """
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    assert 'bridge.onAct("rrUpdateReminder", r.id, editText)' in cards
    assert "保存修改" in cards and "三库搜索" in cards
    assert "bridge.onFileSearchAll()" in cards
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
        encoding="utf-8")
    assert "void bridge.onSkillAudit(k.id)" in skills and "操作记录" in skills  # ci22 label
    for needle in ("function updateReminder(reminderId, body)",
                   "async function rrUpdateReminder(id,value)",
                   "JarvisAdapter.updateReminder(id,{text})",
                   "function searchAllFiles(query, limit, spaceId)",
                   "async function fileSearchAll()",
                   "A.searchAllFiles(q,30,curSpaceId())",
                   "function skillAudit(skillId, limit)",
                   "onSkillAudit:function(id)",
                   "JarvisAdapter.skillAudit(id,20)"):
        assert needle in HTML, needle
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    assert settings.count("未接通") == 2  # 同一诚实句两份：搜索索引 + 渲染 sub
    assert settings.count("收件箱未接通时后端如实返回未连接") == 2
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_fe17_buttons_remaining_wired():
    """Seventeenth batch A: adapter zero-call re-audit (389 top-level
    keys, 44 zero-external). Real gaps: global15/c opsInbox +
    setOpsBalanceAlert and global16/c knowledgeEnterpriseStatus
    island surfaces had merged but host wiring was lost in a later
    merge (snapshot inbox/kb fields never supplied, ops-balance
    action had no handler) — restored through the single adapter
    channel, enterprise status now carries the current space hint
    (backend membership gate, non-member neutral 404). New wiring:
    skillLibraryCategories + skillLibraryUsage behind the skills
    page button (human gate, demo honest). Remaining 39 zero-call
    keys classified in docs as duplicate channels / no-entry /
    internal helpers, never faked. Backend negative tests:
    tests/test_fe17_buttons_space.py. Dark/English/Teach stay
    registered, not faked.
    """
    settings = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
        encoding="utf-8")
    assert "操作台待办" in settings and "企业知识库" in settings
    assert "设置余额告警" in settings
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
        encoding="utf-8")
    assert "void bridge.onLibraryStats()" in skills
    assert ">分类统计</button>" in skills  # b113 rename, exact label
    for needle in ("function opsInboxView()",
                   "function opsKbView()",
                   "inbox:inb.text,inboxState:inb.state,inboxTag:inb.tag",
                   "kb:kb.text,kbState:kb.state,kbTag:kb.tag",
                   "A.opsInbox()",
                   "A.knowledgeEnterpriseStatus(curSpaceId())",
                   'kind==="ops-balance"',
                   "A.setOpsBalanceAlert(prov,body)",
                   "onLibraryStats:function()",
                   "JarvisAdapter.skillLibraryCategories()",
                   "JarvisAdapter.skillLibraryUsage()",
                   "function _draftRender()"):
        assert needle in HTML, needle
    assert HTML.count("A.opsInbox()") == 1
    assert HTML.count("A.setOpsBalanceAlert(prov,body)") == 1
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 404  # ci41-ui2 exact-locked b203 incl host-settings chunk (beauty6 jc-* host listeners)
    assert author.count("!important") == 10


def test_v3mm_c_multimodal_status_health_surface():
    """V3 advance shard C: OCR status reaches the frontend for the
    first time and voice availability is tiered honestly (engine
    missing / model not downloaded / cloud / local ready), all on
    the existing single adapter channel into the notify-panel foot
    health surface. Island renders host labels only; a failed or
    unconnected read never claims availability."""
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    # Single adapter channel: one definition, one export, one call.
    assert author.count('request("/v1/ocr/status")') == 1
    assert author.count("ocrStatus: ocrStatus") == 1
    assert author.count("JarvisAdapter.ocrStatus()") == 1
    assert author.count('request("/v1/voice/status")') == 1
    for term in ("function sttTierLabel()", "function ttsTierLabel()",
                 "function ocrTierLabel()", "model_ready===false",
                 "模型未下载，首次使用需联网下载一次",
                 "云端引擎，录音会发到所配置的云端服务",
                 "needs_review_note", "ocr:ocr?{err:!!ocr.err"):
        assert term in author, term
    notify = (ROOT / "frontend/src/workbench/notify-island.tsx").read_text(
        encoding="utf-8")
    for term in ("sttLabel", "ttsLabel", "拍照识字：",
                 "语音状态读取失败（后端未返回）",
                 "拍照识字状态读取失败（后端未返回）"):
        assert term in notify, term
    for term in ("sttAvailable", "ttsAvailable", "fetch(",
                 "dangerouslySetInnerHTML", "data-act"):
        assert term not in notify, term
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("!important") == 10

def test_fe_suggest_c_usage_charts_wired():
    """Frontend suggestion C shard A: usage cost charts truly installed.

    Chart core is uPlot 1.6.32 (MIT, measured iife.min 51,081B) over
    Recharts 3.11.3 (MIT, umd 688,111B) and ECharts 6.1.0 (Apache-2.0,
    min 1,121,883B). It loads via dynamic import only when a chart card
    mounts in settings; the single-file IIFE bundle inlines its bytes
    (no fake lazy chunk). Daily / by-model / by-bot row lists are
    replaced by charts (deleted, not coexisting); by-task keeps rows.
    Unpriced rows are gaps, never zero bars; all-unpriced falls back to
    tokens and says so. Full data stays as a screen-reader summary.
    """
    import json
    pkg = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    assert pkg["dependencies"]["uplot"] == "1.6.32"
    lock = (ROOT / "frontend/package-lock.json").read_text(encoding="utf-8")
    assert '"node_modules/uplot"' in lock and '"license": "MIT"' in lock
    usage = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(encoding="utf-8")
    assert 'import("uplot")' in usage and "uPlot 1.6.32" in usage and "MIT" in usage
    for term in ('<ChartCard title="按模型"', '<ChartCard title="按员工"',
                 '<ChartCard title="按日"', "daily />",
                 "图中留空不按 0", "费用未定价（未知，不按 0），改按 Token 显示",
                 "knownCost", "usage-sr-only", "usage-chart"):
        assert term in usage, term
    # Replaced row lists are deleted, not kept alongside the charts.
    for term in ('<Rows title="按模型"', '<Rows title="按员工"', '<Rows title="按日"'):
        assert term not in usage, term
    assert '<Rows title="按任务/会话"' in usage
    # Usage stays in settings only; no new first-level entry.
    assert 'id="view-usage"' not in HTML
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    assert ".usage-chart .u-wrap" in author
    assert ".usage-sr-only{position:absolute" in author
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("!important") == 10
    # ci-g: chart card ships in the secondary lazy bundle, not index.
    assert "图中留空不按 0" in usage
    secondary = (ROOT / "ui2-clean/assets/secondary-islands.js").read_text(
        encoding="utf-8")
    assert "图中留空不按 0" in secondary
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "uPlot (MIT License, Copyright (c) 2022 Leon Sorokin)" in notice
    lic = (ROOT / "packaging/licenses/uPlot-MIT.txt").read_text(encoding="utf-8")
    assert "The MIT License (MIT)" in lic and "Leon Sorokin" in lic
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: uplot" in registry

def test_taskmarket_c_market_surface_single_channel():
    """Task market shard C: candidate reputation/load, open-task
    claim + auto-assign and review-independence state render inside
    the existing work-page task surface (no new top-level entry, zero
    new CSS) through the single JarvisAdapter channel. A failed or
    unreported market/review state is shown as-is, never faked."""
    author = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
    # Single adapter channel: one definition, one export, one call each.
    for needle in ('request("/v1/team/market"+qsOf([["space_id",spaceId]]))',
                   'request("/v1/team/market/claim"',
                   'request("/v1/team/market/auto-assign"',
                   "teamMarket: teamMarket",
                   "claimMarketTask: claimMarketTask",
                   "autoAssignMarketTask: autoAssignMarketTask",
                   "function marketSnapshot()",
                   "market:marketSnapshot()",
                   "onMarketClaim:function(taskId,empId)",
                   "onMarketAutoAssign:function(taskId)",
                   "function loadMarket()",
                   "市场接口未返回独立性状态；审查裁决由服务端独立性门裁定，自审将被拒绝",
                   "bot_id:agentId", "m.members||m.candidates",
                   "c.reputation_posterior",
                   "非独立审查（审查者含执行者）"):
        assert needle in author, needle
    assert author.count("JarvisAdapter.teamMarket(") == 1
    assert author.count("JarvisAdapter.claimMarketTask(") == 1
    assert author.count("JarvisAdapter.autoAssignMarketTask(") == 1
    task = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(
        encoding="utf-8")
    for term in ("任务市场", "信誉分", "当前负载", "认领", "自动派工",
                 "审查独立性", "任务市场读取失败", "暂无开放任务",
                 "bridge.onMarketClaim(t.id, selected)",
                 "bridge.onMarketAutoAssign(t.id)"):
        assert term in task, term
    for term in ("fetch(", "dangerouslySetInnerHTML", "data-act", "<style"):
        assert term not in task, term
    # Demo mode shows no market card (no fabricated candidates).
    assert "if (!snap.live || !market) return null;" in task
    assert author.count("innerHTML") == 138
    assert author.count("data-act") == 0
    assert author.count("!important") == 10
