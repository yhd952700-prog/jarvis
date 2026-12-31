// JARVIS dual-engine Node sidecar.
//
// Stateless execution runtime: writes no files, keeps no business
// ledger, holds only ephemeral security state (replay nonces) and
// in-flight counters. Python is the single authority for truth.
//
// Boot contract: the supervisor writes one JSON line to stdin,
//   {"token": "<per-process random>", "host": "127.0.0.1", "port": 0}
// then keeps the pipe open. The token never appears in argv, the
// environment, logs, or on disk. Stdin EOF (parent death) triggers a
// graceful self-shutdown, so the sidecar can never outlive its
// supervisor as an orphan. On listen it prints one ready line to
// stdout; all other stdout/stderr lines are JSON diagnostics without
// secrets.
//
// Zero third-party dependencies (node:http / node:crypto only) and
// erasable types only, so Node >= 24 runs this file directly.

import { createServer } from "node:http";
import type { IncomingMessage, ServerResponse } from "node:http";
import type { Socket } from "node:net";

import {
  MAX_BODY_BYTES,
  METHOD_SCHEMAS,
  isSupportedNodeVersion,
  PROTOCOL_VERSION,
  REQUEST_ENVELOPE_SCHEMA,
  RPC_PATH,
  SIDECAR_VERSION,
  SIGNATURE_HEADER,
  TIMESTAMP_WINDOW_MS,
  RpcError,
  FORBIDDEN_STATE_WRITE_METHODS,
  isLoopbackAddress,
  signResponse,
  validate,
  verifyRequestSignature,
} from "./protocol.ts";
import type { ErrorCode } from "./protocol.ts";
import { dispatchComputerRecovery } from "./computer-recovery.ts";
import { dispatchComputerIdle } from "./computer-idle.ts";
import { dispatchSecurity } from "./security/security-dispatch.ts";
import { dispatchComputerLifecycle } from "./computer-lifecycle.ts";
import { dispatchApproval } from "./approval/approval-dispatch.ts";
import { dispatchComputerLease } from "./computer-lease.ts";
import { dispatchApproval as dispatchApprovalValidate } from "./approval/dispatch.ts";
import { dispatchRoutinesSchedule } from "./routines-schedule.ts";
import { dispatchNaturalSchedule } from "./natural-schedule.ts";
import { dispatchBudgetPolicy } from "./budget-policy.ts";
import { dispatchAccountEmail } from "./account-email.ts";
import { dispatchMemberPolicy } from "./member-policy.ts";
import { dispatchMessagePages } from "./message-pages.ts";
import { dispatchSkillDraft } from "./skill-draft.ts";
import { dispatchSkillPackage } from "./skill-package-plan.ts";
import { dispatchWorkflowDefinition } from "./workflow-definition.ts";
import { dispatchReminderTime } from "./reminder-time.ts";
import { dispatchBotPatrol } from "./bot-patrol.ts";
import { dispatchAuditReconcile } from "./audit-reconcile.ts";
import { dispatchDataRetention } from "./data-retention.ts";
import { executeJob } from "./job.ts";
import { dispatchKnowledgeAbstention } from "./knowledge-abstention.ts";
import { dispatchReviewDebate } from "./review-debate.ts";
import { dispatchLicenseAssessment } from "./license-assessment.ts";
import { dispatchVersionChange } from "./version-change.ts";
import { dispatchIntelProposal } from "./intel-proposal.ts";
import { dispatchProbationGate } from "./probation-gate.ts";
import { dispatchIntelCapability } from "./intel-capability.ts";
import { dispatchVendorPreset } from "./vendor-preset.ts";
import { dispatchSeriesForecast } from "./series-forecast.ts";
import { dispatchDescriptiveStats } from "./descriptive-stats.ts";
import { dispatchArtifactReport } from "./artifact-report.ts";
import { dispatchRateJudgement } from "./rate-judgement.ts";
import { dispatchEvaluationMetrics } from "./evaluation-metrics.ts";
import { dispatchAgreementMetrics } from "./agreement-metrics.ts";
import { dispatchOpsTokenReport } from "./ops-token-report.ts";
import { dispatchEvalReport } from "./evaluation-report.ts";
import { dispatchFleetStatus } from "./fleet-status.ts";
import { dispatchRadarAssessment } from "./radar-assessment.ts";
import { dispatchCostAnomaly } from "./cost-anomaly.ts";
import { dispatchSizingEstimate } from "./sizing-estimate.ts";
import { dispatchL10kBenchmark } from "./l10k-benchmark.ts";
import { dispatchPlannerContract } from "./planner-contract.ts";
import { dispatchKeyLimit } from "./key-limit.ts";
import { dispatchGovernanceDispatch } from "./governance-dispatch.ts";
import { dispatchAutomationGate } from "./automation-gate.ts";
import { dispatchResourceSteward } from "./resource-steward.ts";
import { dispatchRetentionPolicy } from "./retention-policy.ts";
import { dispatchRetentionPlanning } from "./retention-planning.ts";
import { dispatchAvatarPresentation } from "./avatar-presentation.ts";
import { dispatchUpdateChannel } from "./update-channel.ts";
import { dispatchUpdatePolicy } from "./update-policy.ts";
import { dispatchReleaseRecord } from "./release-record.ts";
import { dispatchCompatMatrix } from "./compat-matrix.ts";
import { dispatchSupportTicket } from "./support-ticket.ts";
import { dispatchPluginMigration } from "./plugin-migration.ts";
import { dispatchTwaStatus } from "./twa-status.ts";
import { dispatchVoiceSettings } from "./voice-settings.ts";
import { dispatchGoalNotify } from "./goal-notify.ts";
import { dispatchPushLedger } from "./push-ledger.ts";
import { dispatchBackendDStatus } from "./backend-d-status.ts";
import { dispatchOpsOverview } from "./ops-overview.ts";
import { dispatchDailySummary } from "./daily-summary.ts";
import { dispatchBalanceAlerts } from "./balance-alerts.ts";
import { dispatchSearchFusion } from "./search-fusion.ts";
import { dispatchEvidenceChain } from "./evidence-chain.ts";
import { dispatchDashboardAnalytics } from "./dashboard-analytics.ts";
import { dispatchUsageGrouping } from "./usage-grouping.ts";
import { dispatchLedgerDrilldown } from "./ledger-drilldown.ts";
import { dispatchOpsActivity } from "./ops-activity.ts";
import { dispatchOpsGuard } from "./ops-guard.ts";
import { dispatchOpsFleet } from "./ops-fleet.ts";
import { dispatchRssStatus } from "./rss-status.ts";
import { dispatchConnectivityStatus } from "./connectivity-status.ts";
import { dispatchReasoningParams } from "./reasoning-params.ts";
import { dispatchModelPick } from "./model-pick.ts";
import { dispatchRoutingQuality } from "./routing-quality.ts";
import { dispatchVerificationVerdict } from "./verification-verdict.ts";
import { dispatchRosterPayload } from "./roster-payload.ts";
import { dispatchLocalModel } from "./local-model.ts";
import { dispatchStatusRender } from "./status-render.ts";
import { dispatchHealthJudgement } from "./health-judgement.ts";
import { dispatchBenchmarkJudgement } from "./benchmark-judgement.ts";
import { dispatchLayoutRatios } from "./layout-ratios.ts";
import { dispatchKnowledgeGate } from "./knowledge-gate.ts";
import { dispatchVerificationChecklist } from "./verification-checklist.ts";
import { dispatchDelegationRegistry } from "./delegation-registry.ts";
import { dispatchGoldenGate } from "./golden-gate.ts";
import { dispatchAlertRule } from "./alert-rule.ts";
import { dispatchDeletionProof } from "./deletion-proof.ts";
import { dispatchBreachWindow } from "./breach-window.ts";
import { dispatchSelfupgradeState } from "./selfupgrade-state.ts";
import { dispatchBackupRetention } from "./backup-retention.ts";
import { dispatchDecisionTwin } from "./decision-twin.ts";
import { dispatchWorkingMemory } from "./working-memory.ts";
import { dispatchGoldenRegression } from "./golden-regression.ts";
import { dispatchModelDiscovery } from "./model-discovery.ts";
import { dispatchSeparationAudit } from "./separation-audit.ts";
import { dispatchConsoleContract } from "./console-contract.ts";
import { dispatchSelfmodEvidence } from "./selfmod-evidence.ts";
import { dispatchSubtitleSegments } from "./subtitle-segments.ts";
import { dispatchSafeName } from "./safe-name.ts";
import { dispatchNotifyShorten } from "./notify-shorten.ts";
import { dispatchBriefingSpeech } from "./briefing-speech.ts";
import { dispatchUtf16Slice } from "./utf16-slice.ts";
import { dispatchAssignmentSelect } from "./assignment-select.ts";
import { dispatchAggregateResult } from "./aggregate-result.ts";
import { dispatchSkillUsage } from "./skill-usage.ts";
import { dispatchSkillManifest } from "./skill-manifest.ts";
import { dispatchEconomyBilling } from "./economy-billing.ts";
import { dispatchUsageReport } from "./usage-report.ts";
import { dispatchForecastPresentation } from "./forecast-presentation.ts";
import { dispatchScenarioDefaults } from "./scenario-defaults.ts";
import { dispatchAnomalyThresholds } from "./anomaly-thresholds.ts";
import { dispatchTaskDimensions } from "./task-dimensions.ts";
import { dispatchUsageSpend } from "./usage-spend.ts";
import { dispatchEvaluationAggregate } from "./evaluation-aggregate.ts";
import { dispatchMemorySleep } from "./memory-sleep.ts";
import { dispatchDeathDiagnosis } from "./death-diagnosis.ts";
import { dispatchTeachDraft } from "./teach-draft.ts";
import { dispatchLogCluster } from "./log-cluster.ts";
import { dispatchContractExpiry } from "./contract-expiry.ts";
import { dispatchInboxTriage } from "./inbox-triage.ts";
import { dispatchLedgerJudgement } from "./ledger-judgement.ts";
import { dispatchDocumentLimits } from "./document-limits.ts";
import { dispatchMcpPreset } from "./mcp-preset.ts";
import { dispatchOfflineStatus } from "./offline-status.ts";
import { dispatchChatNav } from "./chat-nav.ts";
import { dispatchOwnerEntries } from "./owner-entries.ts";
import { dispatchPluginList } from "./plugin-list.ts";
import { dispatchMeetingLink } from "./meeting-link.ts";
import { dispatchProjectSummary } from "./project-summary.ts";
import { dispatchConnectAppsSummary } from "./connect-apps-summary.ts";
import { dispatchEmployeeQuality } from "./employee-quality.ts";
import { dispatchTeamSummary } from "./team-summary.ts";
import { dispatchUpstreamError } from "./upstream-error.ts";
import { dispatchFileClassify } from "./file-classify.ts";
import { dispatchModelFailure } from "./model-failure-judgement.ts";
import { dispatchDifficulty } from "./difficulty-judgement.ts";
import { dispatchPerception } from "./perception-judgement.ts";
import { dispatchRebuttal } from "./rebuttal-judgement.ts";
import { dispatchRoutineConfig } from "./routine-config-judgement.ts";
import { dispatchOfficeLayout } from "./office-layout-judgement.ts";
import { dispatchRegistryFields } from "./registry-field-judgement.ts";
import { dispatchScenarioValidation } from "./scenario-validation-judgement.ts";
import { dispatchOrgSnapshot } from "./org-snapshot-judgement.ts";
import { dispatchSeoStructure } from "./seo-structure-judgement.ts";
import { dispatchOrgTemplate } from "./org-template-judgement.ts";
import { dispatchSkillDependency } from "./skill-dependency-judgement.ts";
import { dispatchSkillRecord } from "./skill-record-judgement.ts";
import { dispatchSkillDraftReview } from "./skill-draft-review-judgement.ts";
import { dispatchKnowledgeChunk } from "./knowledge-chunk-judgement.ts";
import { dispatchUpgradeFileManifest } from "./upgrade-file-manifest-judgement.ts";
import { dispatchMarkdownStructure } from "./markdown-structure-judgement.ts";
import { dispatchContentPatrol } from "./content-patrol-judgement.ts";
import { dispatchDeepResearch } from "./deep-research-judgement.ts";
import { dispatchCostCli } from "./cost-cli-judgement.ts";
import { dispatchOrgCli } from "./org-cli-judgement.ts";
import { dispatchSolutionCli } from "./solution-cli-judgement.ts";
import { dispatchRemindersCli } from "./reminders-cli-judgement.ts";
import { dispatchPlanSteps } from "./plan-steps-judgement.ts";
import { dispatchRadarIngest } from "./radar-ingest-judgement.ts";
import { dispatchLlmEval } from "./llm-evaluation-judgement.ts";
import { dispatchCodeGraph } from "./code-graph-judgement.ts";
import { dispatchMorningBriefing } from "./morning-briefing-judgement.ts";
import { dispatchDailyBrief } from "./daily-brief-judgement.ts";
import { dispatchChaosDrill } from "./chaos-drill-judgement.ts";
import { dispatchCostMetering } from "./cost-metering-judgement.ts";
import { dispatchSuggestC } from "./suggest-c-judgement.ts";
import { dispatchGithubDigest } from "./github-digest-judgement.ts";
import { dispatchShellCli } from "./shell-cli-judgement.ts";
import { dispatchMediaImage } from "./media-image-judgement.ts";
import { dispatchMediaVideo } from "./media-video-judgement.ts";
import { dispatchPdfRender } from "./pdf-render-judgement.ts";
import { dispatchLlmJson } from "./llm-json-judgement.ts";
import { dispatchBarcode } from "./barcode-judgement.ts";
import { dispatchIntelBudget } from "./intel-budget-judgement.ts";
import { dispatchSystemJobs } from "./system-jobs-judgement.ts";
import { dispatchIntelWeekly } from "./intel-weekly-judgement.ts";
import { dispatchCostAnomalyJob } from "./cost-anomaly-job-judgement.ts";
import { dispatchTickTrigger } from "./tick-trigger-judgement.ts";
import { dispatchIntervalChain } from "./interval-chain-judgement.ts";
import { dispatchVoiceTranslate } from "./voice-translate-judgement.ts";
import { dispatchOcr } from "./ocr-judgement.ts";
import { dispatchDiarization } from "./diarization-judgement.ts";
import { dispatchAudioDecode } from "./audio-decode-judgement.ts";
import { dispatchTts } from "./tts-judgement.ts";
import { dispatchSessionLifecycle } from "./session-lifecycle-judgement.ts";
import { dispatchBrand } from "./brand-judgement.ts";
import { dispatchSkillFrontmatter } from "./skill-frontmatter-judgement.ts";
import { dispatchNameClean } from "./name-clean-judgement.ts";
import { dispatchDatetimeTool } from "./datetime-tool-judgement.ts";
import { dispatchKnowledgeFiletype } from "./knowledge-filetype-judgement.ts";
import { dispatchMemoryTool } from "./memory-tool-judgement.ts";
import { dispatchFileTool } from "./file-tool-judgement.ts";
import { dispatchCodeRunner } from "./code-runner-judgement.ts";
import { dispatchResearchTool } from "./research-tool-judgement.ts";
import { dispatchMediaTool } from "./media-tool-judgement.ts";
import { dispatchPluginTool } from "./plugin-tool-judgement.ts";
import { dispatchDeepResearchTool } from "./deep-research-tool-judgement.ts";
import { dispatchBuiltinWrapper } from "./builtin-wrapper-judgement.ts";
import { dispatchByteFormat } from "./byte-format-judgement.ts";
import { dispatchCsvGuard } from "./csv-guard-judgement.ts";
import { dispatchPkceVerifier } from "./pkce-verifier-judgement.ts";
import { dispatchDateShape } from "./date-shape-judgement.ts";
import { dispatchMultipartForm } from "./multipart-form-judgement.ts";
import { dispatchCanaryGate } from "./canary-gate-judgement.ts";
import { dispatchCapacityBudget } from "./capacity-budget-judgement.ts";
import { dispatchDiskFull } from "./disk-full-judgement.ts";
import { dispatchSemver } from "./semver-judgement.ts";
import { dispatchDrReadiness } from "./dr-readiness-judgement.ts";
import { dispatchCausalWorld } from "./causal-world-judgement.ts";
import { dispatchOfficeScheduling } from "./office-scheduling-judgement.ts";
import { dispatchOfficeMeeting } from "./office-meeting-judgement.ts";
import { dispatchOfficeDocComments } from "./office-doc-comments-judgement.ts";
import { dispatchLifeStudy } from "./life-study-judgement.ts";
import { dispatchDataAnomaly } from "./data-anomaly-judgement.ts";
import { dispatchDataReport } from "./data-report-judgement.ts";
import { dispatchTopoSort } from "./topo-sort-judgement.ts";
import { dispatchEdgeReadiness } from "./edge-readiness-judgement.ts";
import { dispatchCollabEdit } from "./collab-edit-judgement.ts";
import { dispatchAdapterCatalog } from "./adapter-catalog-judgement.ts";
import { dispatchConnectionsStatus } from "./connections-status-judgement.ts";
import { dispatchComputerStatus } from "./computer-status-judgement.ts";
import { dispatchSkillLibrary } from "./skill-library-judgement.ts";
import { dispatchMarketIntel } from "./market-intel-judgement.ts";
import { dispatchPhishing } from "./phishing-judgement.ts";
import { dispatchPathRewrite } from "./path-rewrite-judgement.ts";
import { dispatchMemoryCli } from "./memory-cli-judgement.ts";
import { dispatchSimultaneous } from "./simultaneous-judgement.ts";
import { dispatchSupportDraft } from "./support-draft-judgement.ts";
import { dispatchEmailRules } from "./email-rules-judgement.ts";
import { dispatchOpinionMonitor } from "./opinion-monitor-judgement.ts";
import { dispatchContractReview } from "./contract-review-judgement.ts";
import { dispatchSocialQueue } from "./social-queue-judgement.ts";
import { dispatchMusicPlaylists } from "./music-playlists-judgement.ts";
import { dispatchAgentCli } from "./agent-cli-judgement.ts";
import { dispatchSkillBinding } from "./skill-binding-judgement.ts";
import { dispatchRssSubscription } from "./rss-subscription-judgement.ts";
import { dispatchCorrectionRules } from "./correction-rules-judgement.ts";
import { dispatchHealthRemind } from "./life-health-remind-judgement.ts";
import { dispatchSupplierCompare } from "./supplier-compare-judgement.ts";
import { dispatchIntelReport } from "./intel-report-judgement.ts";
import { dispatchModelRegistry } from "./model-registry-judgement.ts";
import { dispatchAiDistillRetrieval } from "./ai-distill-retrieval-judgement.ts";
import { dispatchReasoningChainOfThought } from "./reasoning-chain-of-thought-judgement.ts";
import { dispatchReasoningDeductive } from "./reasoning-deductive-judgement.ts";
import { dispatchImageFormat } from "./image-format-judgement.ts";
import { dispatchDesktopFirewall } from "./desktop-firewall-judgement.ts";
import { dispatchDesktopAbout } from "./desktop-about-judgement.ts";
import { dispatchAudioMetadata } from "./audio-metadata-judgement.ts";
import { dispatchMidi } from "./midi-judgement.ts";
import { dispatchIngestJob } from "./ingest-job-judgement.ts";
import { dispatchEventJsonSafe } from "./event-json-safe-judgement.ts";
import { dispatchSignalCoalesce } from "./signal-coalesce-judgement.ts";
import { dispatchKernelsRegistryLookup } from "./kernels-registry-lookup-judgement.ts";
import { dispatchKernelsInitShutdown } from "./kernels-init-shutdown-judgement.ts";
import { dispatchKernelsTransition } from "./kernels-transition-judgement.ts";
import { dispatchKernelsDriveAll } from "./kernels-drive-all-judgement.ts";
import { dispatchKernelsSnapshot } from "./kernels-snapshot-judgement.ts";
import { dispatchKernelsLifecycle } from "./kernels-lifecycle-judgement.ts";
import { dispatchAlertsList } from "./alerts-list-judgement.ts";
import { dispatchOwnerSummary } from "./owner-summary-judgement.ts";
import { dispatchCompetitorWatch } from "./competitor-watch-judgement.ts";
import { dispatchInvoiceFields } from "./invoice-fields-judgement.ts";
import { dispatchIntelRecommendIntent } from "./intel-recommend-intent-judgement.ts";
import { dispatchIntelEvaluatePlan } from "./intel-evaluate-plan-judgement.ts";
import { dispatchContextBudget } from "./context-budget-judgement.ts";
import { dispatchIntelDecision } from "./intel-decision-judgement.ts";
import { dispatchGlobalLegacy } from "./global-legacy-judgement.ts";
import { dispatchRatioValue } from "./ratio-value-judgement.ts";
import { dispatchDurationValue } from "./duration-value-judgement.ts";
import { dispatchPitchValue } from "./pitch-value-judgement.ts";
import { dispatchTimbreValue } from "./timbre-value-judgement.ts";
import { dispatchRateValue } from "./rate-value-judgement.ts";
import { dispatchDeliveryValue } from "./delivery-value-judgement.ts";
import { dispatchCallbackValue } from "./callback-value-judgement.ts";
import { dispatchPriceValue } from "./price-value-judgement.ts";
import { dispatchSpeechValue } from "./speech-value-judgement.ts";
import { dispatchVoiceValue } from "./voice-value-judgement.ts";
import { dispatchBudgetValue } from "./budget-value-judgement.ts";
import { dispatchCostValue } from "./cost-value-judgement.ts";
import { dispatchCheckpointValue } from "./checkpoint-value-judgement.ts";
import { dispatchUsageValue } from "./usage-value-judgement.ts";
import { dispatchRemoteValue } from "./remote-value-judgement.ts";
import { dispatchCircuitValue } from "./circuit-value-judgement.ts";
import { dispatchWarningValue } from "./warning-value-judgement.ts";
import { dispatchVolumeValue } from "./volume-value-judgement.ts";
import { dispatchBoolValue } from "./bool-value-judgement.ts";
import { dispatchCountValue } from "./count-value-judgement.ts";
import { dispatchSizeValue } from "./size-value-judgement.ts";
import { dispatchMoneyAmount } from "./money-amount-judgement.ts";
import { dispatchPagination } from "./pagination-judgement.ts";
import { dispatchExpiry } from "./expiry-judgement.ts";
import { dispatchPoolBounds } from "./pool-bounds-judgement.ts";
import { dispatchErrorDetail } from "./error-detail-judgement.ts";
import { dispatchAcl } from "./acl-judgement.ts";
import { dispatchTotp } from "./totp-judgement.ts";
import { dispatchApiDebug } from "./tech-api-debug-judgement.ts";
import { dispatchDbGuard } from "./tech-db-guard-judgement.ts";
import { dispatchMoneyTime } from "./money-time-judgement.ts";
import { dispatchUploadScan } from "./upload-scan-judgement.ts";
import { dispatchCalendarStore } from "./calendar-store-judgement.ts";
import { dispatchOfficeEsign } from "./office-esign-judgement.ts";
import { dispatchLifeHousehold } from "./life-household-judgement.ts";
import { dispatchLifeShopping } from "./life-shopping-judgement.ts";
import { dispatchLifeTrips } from "./life-trips-judgement.ts";
import { dispatchCostRouting } from "./cost-routing-judgement.ts";
import { dispatchAvatarId } from "./avatar-id-judgement.ts";
import { dispatchNoWindowFlags } from "./no-window-flags-judgement.ts";
import { dispatchListenerRemove } from "./listener-remove-judgement.ts";
import { dispatchAlertSinks } from "./alert-sinks-judgement.ts";
import { dispatchStopLog } from "./stop-log-judgement.ts";
import { dispatchWindowIcon } from "./window-icon-judgement.ts";
import { dispatchTrayIcons } from "./tray-icons-judgement.ts";
import { dispatchUpgradeVersion } from "./upgrade-version-judgement.ts";
import { dispatchHtmlText } from "./html-text-judgement.ts";
import { dispatchLinkHeader } from "./link-header-judgement.ts";
import { dispatchWebExtract } from "./web-extract-judgement.ts";
import { dispatchCenterStatus } from "./center-status-judgement.ts";
import { dispatchIsoTime } from "./iso-time-judgement.ts";
import { dispatchArtifactsCli } from "./artifacts-cli-judgement.ts";
import { dispatchSearchTokens } from "./search-tokens-judgement.ts";
import { dispatchCorrection } from "./correction-judgement.ts";
import { dispatchBuildInfo } from "./build-info-judgement.ts";
import { dispatchDependencyProbe } from "./dependency-probe-judgement.ts";
import { dispatchSqliteNoMmap } from "./sqlite-no-mmap-judgement.ts";
import { dispatchPidProbe } from "./pid-probe-judgement.ts";
import { dispatchSystemMetrics } from "./system-metrics-judgement.ts";
import { dispatchDeadLetter } from "./dead-letter-judgement.ts";
import { dispatchPercentile } from "./percentile-judgement.ts";
import { dispatchChunking } from "./chunking-judgement.ts";
import { dispatchWindowing } from "./windowing-judgement.ts";
import { dispatchDatedArchive } from "./dated-archive-judgement.ts";
import { dispatchTextDecode } from "./text-decode-judgement.ts";
import { dispatchLifeCare } from "./life-care-judgement.ts";
import { dispatchVoiceTurns } from "./voice-turns-judgement.ts";
import { dispatchBusinessCard } from "./business-card-judgement.ts";
import { dispatchSurveyAnalysis } from "./survey-analysis-judgement.ts";
import { dispatchFeatureFlags } from "./feature-flags-judgement.ts";
import { dispatchTextTable } from "./text-table-judgement.ts";
import { dispatchResumableUpload } from "./resumable-upload-judgement.ts";
import { dispatchImageBatch } from "./image-batch-judgement.ts";
import { dispatchGraphSummary } from "./graph-summary-judgement.ts";
import { dispatchActivityRows } from "./activity-rows-judgement.ts";
import { dispatchTeamReconcile } from "./team-reconcile-judgement.ts";
import { dispatchVad } from "./vad-judgement.ts";
import { dispatchStt } from "./stt-judgement.ts";
import { dispatchTaskPriority } from "./task-priority-judgement.ts";
import { dispatchReminderSettings } from "./reminder-settings-judgement.ts";
import { dispatchDailyRun } from "./daily-run-judgement.ts";
import { dispatchRuntime } from "./runtime/runtime-contract.ts";

interface BootConfig {
  token: string;
  host: string;
  port: number;
}

const startedAt = Date.now();
let inFlight = 0;
let shuttingDown = false;
const replayCache = new Map<string, number>();
// Sized past the maximum legitimate rate x retention: the
// supervisor queues its own calls at 48 slots and measured
// ~870 signed calls/s on this host, entries now expire exactly
// when their timestamp leaves the 30s acceptance window, so
// legitimate load peaks near 26k live nonces. The old 10_000
// cap with 60s retention saturated in ~12s of legitimate load
// and 503-rejected every call -- health included -- for ~45s,
// so the watchdog killed the healthy sidecar into the same
// load and burned the restart budget. 100_000 bounds memory
// (~tens of MB worst case) while staying unreachable for the
// one legitimate caller.
const REPLAY_CACHE_MAX = 100_000;
let replayCacheLastPruneMs = 0;

function logDiagnostic(event: string, fields: Record<string, unknown> = {}): void {
  process.stderr.write(
    JSON.stringify({ event, pid: process.pid, ...fields }) + "\n",
  );
}

function fatal(code: ErrorCode, message: string): never {
  logDiagnostic("fatal", { code, message });
  process.exit(2);
}

function parseBootConfig(line: string): BootConfig {
  let parsed: unknown;
  try {
    parsed = JSON.parse(line);
  } catch {
    fatal("CONTRACT_INVALID", "boot config is not valid JSON");
  }
  if (typeof parsed !== "object" || parsed === null ||
      Array.isArray(parsed)) {
    // `null` used to crash Object.keys with an uncaught stack
    // (exit 1); every malformed boot gets the one fatal JSON.
    fatal("CONTRACT_INVALID", "boot config must be a JSON object");
  }
  const config = parsed as Record<string, unknown>;
  const keys = Object.keys(config).sort();
  if (JSON.stringify(keys) !== JSON.stringify(["host", "port", "token"])) {
    fatal("CONTRACT_INVALID", "boot config must have exactly token/host/port");
  }
  if (typeof config.token !== "string" || config.token.length < 32) {
    fatal("AUTH_TOKEN_MISSING", "boot token missing or too short");
  }
  if (typeof config.host !== "string" || !isLoopbackAddress(config.host)) {
    fatal(
      "NETWORK_NON_LOOPBACK",
      "sidecar host must be a literal loopback address",
    );
  }
  if (
    typeof config.port !== "number" ||
    !Number.isInteger(config.port) ||
    config.port < 0 ||
    config.port > 65535
  ) {
    fatal("CONTRACT_INVALID", "boot port must be an integer in 0..65535");
  }
  return {
    token: config.token as string,
    host: config.host as string,
    port: config.port as number,
  };
}

function pruneReplayCache(now: number, force = false): void {
  // Amortized: a full-map scan on every request made the cache
  // itself a per-request O(n) tax under exactly the load that
  // fills it. Prune at most once a second, plus whenever the
  // saturation verdict depends on it (force). Expiry is the
  // last instant the timestamp still passes the acceptance
  // window, so entries die only strictly after it.
  if (!force && now - replayCacheLastPruneMs < 1_000) return;
  replayCacheLastPruneMs = now;
  for (const [nonce, expiry] of replayCache) {
    if (expiry < now) replayCache.delete(nonce);
  }
}

function sendJson(
  res: ServerResponse,
  token: string,
  requestId: string,
  status: number,
  payload: Record<string, unknown>,
): void {
  const body = Buffer.from(JSON.stringify(payload), "utf8");
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Content-Length": String(body.length),
    [SIGNATURE_HEADER]: signResponse(token, requestId, body),
  });
  res.end(body);
}

function sendError(
  res: ServerResponse,
  token: string,
  requestId: string,
  error: RpcError,
): void {
  sendJson(res, token, requestId, error.status, {
    protocol: PROTOCOL_VERSION,
    id: requestId,
    ok: false,
    error: {
      code: error.code,
      message: error.message.slice(0, 512),
      retryable: error.retryable,
    },
  });
}

function readBody(req: IncomingMessage): Promise<Buffer> {
  return new Promise((resolve, reject) => {
    const chunks: Buffer[] = [];
    let total = 0;
    let settled = false;
    const fail = (error: RpcError): void => {
      if (settled) return;
      settled = true;
      reject(error);
    };
    req.on("data", (chunk: Buffer) => {
      if (settled) return;
      total += chunk.length;
      if (total > MAX_BODY_BYTES) {
        // Pause, never destroy here: destroying the request
        // reset the socket before the handler could answer, so
        // oversize bodies got an empty response instead of the
        // contracted signed 413. The handler flushes the error,
        // then closes the unread-body socket.
        req.pause();
        fail(
          new RpcError("REQUEST_TOO_LARGE", "request body exceeds limit", 413),
        );
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      if (settled) return;
      settled = true;
      resolve(Buffer.concat(chunks));
    });
    req.on("error", () =>
      fail(new RpcError("CONTRACT_INVALID", "request stream failed", 400)),
    );
  });
}

function sleepAbortable(ms: number, req: IncomingMessage): Promise<boolean> {
  // Resolves true when the delay elapsed, false when the client went away.
  return new Promise((resolve) => {
    if (ms <= 0) {
      resolve(true);
      return;
    }
    const timer = setTimeout(() => {
      req.off("close", onClose);
      resolve(true);
    }, ms);
    const onClose = (): void => {
      clearTimeout(timer);
      resolve(false);
    };
    req.on("close", onClose);
  });
}

async function dispatch(
  method: string,
  params: Record<string, unknown>,
  req: IncomingMessage,
  envelopeSpaceId?: string,
): Promise<Record<string, unknown> | null> {
  const uptimeMs = Date.now() - startedAt;
  switch (method) {
    case "handshake":
      return {
        protocol: PROTOCOL_VERSION,
        sidecar_version: SIDECAR_VERSION,
        node_version: process.version,
        pid: process.pid,
        methods: Object.keys(METHOD_SCHEMAS),
        stateless: true,
        uptime_ms: uptimeMs,
      };
    case "health":
      return {
        status: "ok",
        uptime_ms: uptimeMs,
        in_flight: inFlight,
        rss_bytes: process.memoryUsage().rss,
      };
    case "probe.echo": {
      const delayMs = (params.delay_ms as number | undefined) ?? 0;
      const elapsed = await sleepAbortable(delayMs, req);
      if (!elapsed) return null; // client cancelled; nobody to answer
      return { message: params.message as string, delay_ms: delayMs };
    }
    case "computer.recovery": {
      // Space layer (final): signed envelope space must match params space.
      if (!envelopeSpaceId || envelopeSpaceId !== params.space_id) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      try {
        const outcome = dispatchComputerRecovery({
          space_id: params.space_id as string,
          method: params.op as string,
          params: params.payload as Record<string, unknown>,
        } as never);
        return { outcome: outcome as Record<string, unknown> };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        throw new RpcError("CONTRACT_INVALID", `${name}: ${message}`, 400);
      }
    }
    case "computer.lifecycle":
    case "approval.face": {
      // Converged backend-five3 surface. Envelope space, when present,
      // must match params space; an empty params space reaches the
      // approval guard, which refuses space_missing (fail closed).
      // The payload's own spaceId is the operative context for these
      // ops (validateSpaceContext / wake), so a payload claiming a
      // Space must claim exactly the params Space AND carry it in the
      // signed envelope -- the same guard approval.validate applies.
      // Spaceless pure ops (info / idlePolicy / permissionCommand
      // with no claimed Space) stay spaceless.
      if (envelopeSpaceId && envelopeSpaceId !== params.space_id) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      const payloadSpace = (params.payload as Record<string, unknown>)
        ?.spaceId;
      const claimed = typeof payloadSpace === "string"
        ? payloadSpace.trim()
        : "";
      if (claimed && (claimed !== params.space_id || !envelopeSpaceId)) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      try {
        const outcome = method === "computer.lifecycle"
          ? dispatchComputerLifecycle(
              params.op as string,
              params.payload as Record<string, unknown>,
            )
          : dispatchApproval(
              params.op as string,
              params.payload as Record<string, unknown>,
            );
        return { outcome: outcome as Record<string, unknown> };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        const reason = (error as { reason?: string }).reason;
        throw new RpcError(
          "CONTRACT_INVALID",
          reason ? `${name}[${reason}]: ${message}` : `${name}: ${message}`,
          400,
        );
      }
    }
    case "computer.idle":
    case "security.sandbox_validate":
    case "security.tool_policy":
    case "routines.schedule":
    case "routines.natural":
    case "budget.policy":
    case "account.email":
    case "member.policy":
    case "message.pages":
    case "skill.draft":
    case "skill.package":
    case "workflow.definition":
    case "reminders.parse":
    case "bot.patrol":
    case "audit.reconcile":
    case "data.retention":
    case "knowledge.abstention":
    case "review.debate":
    case "license.assessment":
    case "version.change":
    case "intel.proposal":
    case "probation.gate":
    case "intel.capability":
    case "vendor.preset":
    case "forecast.series":
    case "stats.descriptive":
    case "artifacts.report":
    case "rate.judgement":
    case "evaluation.metrics":
    case "evaluation.agreement":
    case "ops.token_report":
    case "evaluation.report":
    case "fleet.status":
    case "radar.assessment":
    case "cost.anomaly":
    case "sizing.estimate":
    case "l10k.benchmark":
    case "planner.contract":
    case "key.limit":
    case "governance.dispatch":
    case "automation.gate":
    case "resource.steward":
    case "retention.policy":
    case "retention.planning":
    case "avatar.presentation":
    case "update.channel":
    case "update.policy":
    case "release.record":
    case "compat.matrix":
    case "support.ticket":
    case "plugin.migration":
    case "twa.status":
    case "voice.settings":
    case "goal.notify":
    case "push.ledger":
    case "ops.backend_d":
    case "ops.overview":
    case "ops.daily_summary":
    case "ops.balance_alerts":
    case "search.fusion":
    case "evidence.chain":
    case "dashboard.analytics":
    case "usage.grouping":
    case "ops.drilldown":
    case "ops.activity":
    case "ops.guard":
    case "ops.fleet":
    case "rss.status":
    case "connectivity.status":
    case "reasoning.params":
    case "model.pick":
    case "routing.quality":
    case "verification.verdict":
    case "roster.payload":
    case "local.model":
    case "status.render":
    case "health.judgement":
    case "benchmark.judgement":
    case "layout.ratios":
    case "knowledge.gate":
    case "verification.checklist":
    case "delegation.registry":
    case "golden.gate":
    case "alert.rule":
    case "deletion.proof":
    case "breach.window":
    case "selfupgrade.state":
    case "backup.retention":
    case "decision.twin":
    case "working.memory":
    case "golden.regression":
    case "model.discovery":
    case "upgrade.separation":
    case "upgrade.console_contract":
    case "selfmod.evidence":
    case "voice.subtitle_segments":
    case "export.safe_name":
    case "notify.shorten":
    case "briefing.speech":
    case "utf16.slice":
    case "assignment.select":
    case "orchestration.aggregate":
    case "skill.usage":
    case "skill.manifest":
    case "economy.billing":
    case "usage.report":
    case "forecast.presentation":
    case "metrics.scenario_defaults":
    case "metrics.anomaly_thresholds":
    case "metrics.task_dimensions":
    case "metrics.usage_spend":
    case "evaluation.aggregate":
    case "memory.sleep":
    case "death.diagnosis":
    case "teach.draft":
    case "log.cluster":
    case "contract.expiry":
    case "inbox.triage":
    case "ledger.judgement":
    case "documents.limits":
    case "mcp.presets":
    case "offline.status":
    case "chat.nav":
    case "owner.entries":
    case "plugins.list":
    case "meetings.link":
    case "projects.summary":
    case "connectapps.summary":
    case "employees.quality":
    case "team.summary":
    case "upstream.error":
    case "file.classify":
    case "model.failure":
    case "difficulty.classify":
    case "perception.judgement":
    case "rebuttal.judgement":
    case "routine.config":
    case "office.layout":
    case "registry.fields":
    case "scenario.validation":
    case "org.snapshot":
    case "seo.structure":
    case "org.template":
    case "skill.dependency":
    case "skill.record":
    case "skill.draft_review":
    case "knowledge.chunk":
    case "upgrade.file_manifest":
    case "markdown.structure":
    case "content.patrol":
    case "research.deep":
    case "cost.cli":
    case "org.cli":
    case "solution.cli":
    case "reminders.cli":
    case "plan.steps":
    case "radar.ingest":
    case "evaluation.llm_eval":
    case "code.graph":
    case "briefing.morning":
    case "brief.daily":
    case "chaos.drill":
    case "cost.metering":
    case "suggest.c":
    case "github.digest":
    case "shell.cli":
    case "media.image":
    case "media.video":
    case "pdf.render":
    case "llm.json":
    case "barcode.decode":
    case "intel.budget":
    case "system.jobs":
    case "intel.weekly":
    case "cost.anomaly_job":
    case "voice.translate":
    case "ocr.judgement":
    case "voice.diarization":
    case "voice.audio_decode":
    case "voice.tts":
    case "session.lifecycle":
    case "brand.judgement":
    case "skill.frontmatter":
    case "name.clean":
    case "datetime.tool":
    case "knowledge.filetype":
    case "memory.tool":
    case "file.tool":
    case "code.runner":
    case "research.tool":
    case "media.tool":
    case "plugin.tool":
    case "deep_research.tool":
    case "builtin.wrapper":
    case "byte.format":
    case "csv.guard":
    case "pkce.verifier":
    case "date.shape":
    case "multipart.form":
    case "canary.gate":
    case "capacity.budget":
    case "disk.full":
    case "semver.judgement":
    case "dr.readiness":
    case "causal.world":
    case "office.scheduling":
    case "office.meeting":
    case "office.doc_comments":
    case "life.study":
    case "data.anomaly":
    case "data.report":
    case "topo.sort":
    case "edge.readiness":
    case "collab.edit":
    case "adapter.catalog":
    case "connections.status":
    case "computer.status":
    case "skill.library":
    case "data.market_intel":
    case "security.phishing":
    case "backup.path_rewrite":
    case "memory.cli":
    case "voice.simultaneous":
    case "support.draft":
    case "email.rules":
    case "opinion.monitor":
    case "contract.review":
    case "social.queue":
    case "music.playlists":
    case "agent.cli":
    case "skill.binding":
    case "rss.subscription":
    case "correction.rules":
    case "health.remind":
    case "supplier.compare":
    case "intel.report":
    case "model.registry":
    case "ai.distill_retrieval":
    case "reasoning.chain_of_thought":
    case "reasoning.deductive":
    case "media.image_format":
    case "desktop.firewall":
    case "desktop.about":
    case "music.metadata":
    case "music.midi":
    case "ops.ingest_job":
    case "ops.event_json_safe":
    case "ops.signal_coalesce":
    case "ops.kernels_registry_lookup":
    case "ops.kernels_init_shutdown":
    case "ops.kernels_transition":
    case "ops.kernels_drive_all":
    case "ops.kernels_snapshot":
    case "ops.kernels_lifecycle":
    case "ops.alerts_list":
    case "ops.owner_summary":
    case "data.competitor_watch":
    case "office.invoice_fields":
    case "intel.recommend_intent":
    case "intel.evaluate_plan":
    case "context.budget":
    case "intel.decision":
    case "ratio.value":
    case "duration.value":
    case "pitch.value":
    case "timbre.value":
    case "rate.value":
    case "delivery.value":
    case "callback.value":
    case "price.value":
    case "speech.value":
    case "voice.value":
    case "budget.value":
    case "cost.value":
    case "checkpoint.value":
    case "usage.value":
    case "remote.value":
    case "circuit.value":
    case "warning.value":
    case "volume.value":
    case "bool.value":
    case "count.value":
    case "size.value":
    case "money.amount":
    case "list.pagination":
    case "security.expiry":
    case "pool.bounds":
    case "error.detail":
    case "security.acl":
    case "security.totp":
    case "tech.api_debug":
    case "tech.db_guard":
    case "money.time":
    case "space.legacy_claim":
    case "security.upload_scan":
    case "calendar.store":
    case "office.esign":
    case "life.household":
    case "life.shopping":
    case "life.trips":
    case "cost_routing.grade":
    case "avatar_id.validate":
    case "desktop.no_window_flags":
    case "listeners.remove":
    case "alerts.sinks":
    case "gateway.stop_log":
    case "window.icon":
    case "tray.icons":
    case "upgrade.version":
    case "html.text":
    case "link.header":
    case "web.extract":
    case "center.status":
    case "iso.time":
    case "artifacts.cli":
    case "search.tokens":
    case "intel.correction":
    case "build.info":
    case "dependency.probe":
    case "sqlite.no_mmap":
    case "process.pid_probe":
    case "system.metrics":
    case "hooks.dead_letter":
    case "stats.percentile":
    case "batch.chunked":
    case "window.sliding":
    case "archive.dated":
    case "text.decode":
    case "life.care":
    case "voice.turns":
    case "office.business_card":
    case "survey.analysis":
    case "feature.flags":
    case "text.table":
    case "upload.resumable":
    case "media.image_batch":
    case "intel.graph_summary":
    case "activity.rows":
    case "team.reconcile":
    case "voice.vad":
    case "voice.stt":
    case "task.priority":
    case "reminder.settings":
    case "scheduler.daily_run":
    case "scheduler.interval_chain":
    case "scheduler.tick_trigger": {
      // Space layer (final): signed envelope space must match params space.
      if (!envelopeSpaceId || envelopeSpaceId !== params.space_id) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      try {
        const outcome = method === "computer.idle"
          ? dispatchComputerIdle({
              space_id: params.space_id as string,
              method: params.op as string,
              params: params.payload as Record<string, unknown>,
            } as never)
          : method === "routines.schedule"
            ? dispatchRoutinesSchedule({
                space_id: params.space_id as string,
                method: params.op as string,
                params: params.payload as Record<string, unknown>,
              })
            : method === "routines.natural"
              ? dispatchNaturalSchedule({
                  space_id: params.space_id as string,
                  method: params.op as string,
                  params: params.payload as Record<string, unknown>,
                })
            : method === "budget.policy"
              ? dispatchBudgetPolicy({
                  space_id: params.space_id as string,
                  method: params.op as string,
                  params: params.payload as Record<string, unknown>,
                })
              : method === "account.email"
                ? dispatchAccountEmail({
                    space_id: params.space_id as string,
                    method: params.op as string,
                    params: params.payload as Record<string, unknown>,
                  })
                : method === "member.policy"
                  ? dispatchMemberPolicy({
                      space_id: params.space_id as string,
                      method: params.op as string,
                      params: params.payload as Record<string, unknown>,
                    })
                  : method === "message.pages"
                    ? dispatchMessagePages({
                        space_id: params.space_id as string,
                        method: params.op as string,
                        params: params.payload as Record<string, unknown>,
                      })
                    : method === "skill.draft"
                      ? dispatchSkillDraft({
                          space_id: params.space_id as string,
                          method: params.op as string,
                          params: params.payload as Record<string, unknown>,
                        })
                      : method === "skill.package"
                        ? dispatchSkillPackage({
                            space_id: params.space_id as string,
                            method: params.op as string,
                            params: params.payload as Record<string, unknown>,
                          })
                        : method === "workflow.definition"
                          ? dispatchWorkflowDefinition({
                              space_id: params.space_id as string,
                              method: params.op as string,
                              params: params.payload as Record<string, unknown>,
                            })
                          : method === "reminders.parse"
                            ? dispatchReminderTime({
                                space_id: params.space_id as string,
                                method: params.op as string,
                                params: params.payload as Record<string, unknown>,
                              })
                            : method === "bot.patrol"
                              ? dispatchBotPatrol({
                                  space_id: params.space_id as string,
                                  method: params.op as string,
                                  params: params.payload as Record<string, unknown>,
                                })
                              : method === "audit.reconcile"
                                ? dispatchAuditReconcile({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "data.retention"
                                ? dispatchDataRetention({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "review.debate"
                                ? dispatchReviewDebate({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "knowledge.abstention"
                                ? dispatchKnowledgeAbstention({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "license.assessment"
                                ? dispatchLicenseAssessment({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "version.change"
                                ? dispatchVersionChange({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "intel.proposal"
                                ? dispatchIntelProposal({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "probation.gate"
                                ? dispatchProbationGate({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "intel.capability"
                                ? dispatchIntelCapability({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                              : method === "vendor.preset"
                                ? dispatchVendorPreset({
                                    space_id: params.space_id as string,
                                    method: params.op as string,
                                    params: params.payload as Record<string, unknown>,
                                  })
                                : method === "forecast.series"
                                  ? dispatchSeriesForecast({
                                      space_id: params.space_id as string,
                                      method: params.op as string,
                                      params: params.payload as Record<string, unknown>,
                                    })
                                  : method === "stats.descriptive"
                                    ? dispatchDescriptiveStats({
                                        space_id: params.space_id as string,
                                        method: params.op as string,
                                        params: params.payload as Record<string, unknown>,
                                      })
                                    : method === "artifacts.report"
                                      ? dispatchArtifactReport({
                                          space_id: params.space_id as string,
                                          method: params.op as string,
                                          params: params.payload as Record<string, unknown>,
                                        })
                                      : method === "rate.judgement"
                                        ? dispatchRateJudgement({
                                            space_id: params.space_id as string,
                                            method: params.op as string,
                                            params: params.payload as Record<string, unknown>,
                                          })
                                        : method === "evaluation.metrics"
                                          ? dispatchEvaluationMetrics({
                                              space_id: params.space_id as string,
                                              method: params.op as string,
                                              params: params.payload as Record<string, unknown>,
                                            })
                                          : method === "evaluation.agreement"
                                            ? dispatchAgreementMetrics({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.token_report"
                                            ? dispatchOpsTokenReport({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "evaluation.report"
                                            ? dispatchEvalReport({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "fleet.status"
                                            ? dispatchFleetStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "radar.assessment"
                                            ? dispatchRadarAssessment({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "cost.anomaly"
                                            ? dispatchCostAnomaly({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "sizing.estimate"
                                            ? dispatchSizingEstimate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "l10k.benchmark"
                                            ? dispatchL10kBenchmark({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "planner.contract"
                                            ? dispatchPlannerContract({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "key.limit"
                                            ? dispatchKeyLimit({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "governance.dispatch"
                                            ? dispatchGovernanceDispatch({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "automation.gate"
                                            ? dispatchAutomationGate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "resource.steward"
                                            ? dispatchResourceSteward({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "retention.policy"
                                            ? dispatchRetentionPolicy({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "retention.planning"
                                            ? dispatchRetentionPlanning({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "avatar.presentation"
                                            ? dispatchAvatarPresentation({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "update.channel"
                                            ? dispatchUpdateChannel({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "update.policy"
                                            ? dispatchUpdatePolicy({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "release.record"
                                            ? dispatchReleaseRecord({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "compat.matrix"
                                            ? dispatchCompatMatrix({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "support.ticket"
                                            ? dispatchSupportTicket({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "plugin.migration"
                                            ? dispatchPluginMigration({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "twa.status"
                                            ? dispatchTwaStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.settings"
                                            ? dispatchVoiceSettings({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "goal.notify"
                                            ? dispatchGoalNotify({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "push.ledger"
                                            ? dispatchPushLedger({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.backend_d"
                                            ? dispatchBackendDStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.overview"
                                            ? dispatchOpsOverview({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.daily_summary"
                                            ? dispatchDailySummary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.balance_alerts"
                                            ? dispatchBalanceAlerts({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "search.fusion"
                                            ? dispatchSearchFusion({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "evidence.chain"
                                            ? dispatchEvidenceChain({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "dashboard.analytics"
                                            ? dispatchDashboardAnalytics({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "usage.grouping"
                                            ? dispatchUsageGrouping({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.drilldown"
                                            ? dispatchLedgerDrilldown({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.activity"
                                            ? dispatchOpsActivity({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.guard"
                                            ? dispatchOpsGuard({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.fleet"
                                            ? dispatchOpsFleet({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "rss.status"
                                            ? dispatchRssStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "connectivity.status"
                                            ? dispatchConnectivityStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "reasoning.params"
                                            ? dispatchReasoningParams({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "model.pick"
                                            ? dispatchModelPick({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "routing.quality"
                                            ? dispatchRoutingQuality({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "verification.verdict"
                                            ? dispatchVerificationVerdict({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "roster.payload"
                                            ? dispatchRosterPayload({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "local.model"
                                            ? dispatchLocalModel({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "status.render"
                                            ? dispatchStatusRender({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "health.judgement"
                                            ? dispatchHealthJudgement({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "benchmark.judgement"
                                            ? dispatchBenchmarkJudgement({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "layout.ratios"
                                            ? dispatchLayoutRatios({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "knowledge.gate"
                                            ? dispatchKnowledgeGate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "verification.checklist"
                                            ? dispatchVerificationChecklist({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "delegation.registry"
                                            ? dispatchDelegationRegistry({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "golden.gate"
                                            ? dispatchGoldenGate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "alert.rule"
                                            ? dispatchAlertRule({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "deletion.proof"
                                            ? dispatchDeletionProof({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "breach.window"
                                            ? dispatchBreachWindow({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "selfupgrade.state"
                                            ? dispatchSelfupgradeState({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "backup.retention"
                                            ? dispatchBackupRetention({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "decision.twin"
                                            ? dispatchDecisionTwin({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "working.memory"
                                            ? dispatchWorkingMemory({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "golden.regression"
                                            ? dispatchGoldenRegression({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "model.discovery"
                                            ? dispatchModelDiscovery({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "upgrade.separation"
                                            ? dispatchSeparationAudit({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "upgrade.console_contract"
                                            ? dispatchConsoleContract({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "selfmod.evidence"
                                            ? dispatchSelfmodEvidence({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.subtitle_segments"
                                            ? dispatchSubtitleSegments({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "export.safe_name"
                                            ? dispatchSafeName({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "notify.shorten"
                                            ? dispatchNotifyShorten({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "briefing.speech"
                                            ? dispatchBriefingSpeech({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "utf16.slice"
                                            ? dispatchUtf16Slice({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "assignment.select"
                                            ? dispatchAssignmentSelect({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "orchestration.aggregate"
                                            ? dispatchAggregateResult({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.usage"
                                            ? dispatchSkillUsage({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.manifest"
                                            ? dispatchSkillManifest({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "economy.billing"
                                            ? dispatchEconomyBilling({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "usage.report"
                                            ? dispatchUsageReport({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "forecast.presentation"
                                            ? dispatchForecastPresentation({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "metrics.scenario_defaults"
                                            ? dispatchScenarioDefaults({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "metrics.anomaly_thresholds"
                                            ? dispatchAnomalyThresholds({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "metrics.task_dimensions"
                                            ? dispatchTaskDimensions({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "metrics.usage_spend"
                                            ? dispatchUsageSpend({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "evaluation.aggregate"
                                            ? dispatchEvaluationAggregate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "memory.sleep"
                                            ? dispatchMemorySleep({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "death.diagnosis"
                                            ? dispatchDeathDiagnosis({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "teach.draft"
                                            ? dispatchTeachDraft({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "log.cluster"
                                            ? dispatchLogCluster({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "contract.expiry"
                                            ? dispatchContractExpiry({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "inbox.triage"
                                            ? dispatchInboxTriage({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ledger.judgement"
                                            ? dispatchLedgerJudgement({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "documents.limits"
                                            ? dispatchDocumentLimits({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "mcp.presets"
                                            ? dispatchMcpPreset({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "offline.status"
                                            ? dispatchOfflineStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "chat.nav"
                                            ? dispatchChatNav({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "owner.entries"
                                            ? dispatchOwnerEntries({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "plugins.list"
                                            ? dispatchPluginList({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "meetings.link"
                                            ? dispatchMeetingLink({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "projects.summary"
                                            ? dispatchProjectSummary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "connectapps.summary"
                                            ? dispatchConnectAppsSummary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "employees.quality"
                                            ? dispatchEmployeeQuality({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "team.summary"
                                            ? dispatchTeamSummary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "upstream.error"
                                            ? dispatchUpstreamError({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "file.classify"
                                            ? dispatchFileClassify({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "model.failure"
                                            ? dispatchModelFailure({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "difficulty.classify"
                                            ? dispatchDifficulty({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "perception.judgement"
                                            ? dispatchPerception({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "rebuttal.judgement"
                                            ? dispatchRebuttal({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "routine.config"
                                            ? dispatchRoutineConfig({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.layout"
                                            ? dispatchOfficeLayout({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "registry.fields"
                                            ? dispatchRegistryFields({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "scenario.validation"
                                            ? dispatchScenarioValidation({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "org.snapshot"
                                            ? dispatchOrgSnapshot({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "seo.structure"
                                            ? dispatchSeoStructure({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "org.template"
                                            ? dispatchOrgTemplate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.dependency"
                                            ? dispatchSkillDependency({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.record"
                                            ? dispatchSkillRecord({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.draft_review"
                                            ? dispatchSkillDraftReview({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "knowledge.chunk"
                                            ? dispatchKnowledgeChunk({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "upgrade.file_manifest"
                                            ? dispatchUpgradeFileManifest({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "markdown.structure"
                                            ? dispatchMarkdownStructure({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "content.patrol"
                                            ? dispatchContentPatrol({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "research.deep"
                                            ? dispatchDeepResearch({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "cost.cli"
                                            ? dispatchCostCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "org.cli"
                                            ? dispatchOrgCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "solution.cli"
                                            ? dispatchSolutionCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "reminders.cli"
                                            ? dispatchRemindersCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "plan.steps"
                                            ? dispatchPlanSteps({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "radar.ingest"
                                            ? dispatchRadarIngest({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "evaluation.llm_eval"
                                            ? dispatchLlmEval({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "code.graph"
                                            ? dispatchCodeGraph({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "briefing.morning"
                                            ? dispatchMorningBriefing({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "brief.daily"
                                            ? dispatchDailyBrief({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "chaos.drill"
                                            ? dispatchChaosDrill({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "cost.metering"
                                            ? dispatchCostMetering({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "suggest.c"
                                            ? dispatchSuggestC({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "github.digest"
                                            ? dispatchGithubDigest({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "shell.cli"
                                            ? dispatchShellCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "media.image"
                                            ? dispatchMediaImage({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "media.video"
                                            ? dispatchMediaVideo({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "pdf.render"
                                            ? dispatchPdfRender({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "llm.json"
                                            ? dispatchLlmJson({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "barcode.decode"
                                            ? dispatchBarcode({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.budget"
                                            ? dispatchIntelBudget({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "system.jobs"
                                            ? dispatchSystemJobs({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.weekly"
                                            ? dispatchIntelWeekly({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "cost.anomaly_job"
                                            ? dispatchCostAnomalyJob({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.translate"
                                            ? dispatchVoiceTranslate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ocr.judgement"
                                            ? dispatchOcr({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.diarization"
                                            ? dispatchDiarization({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.audio_decode"
                                            ? dispatchAudioDecode({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.tts"
                                            ? dispatchTts({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "session.lifecycle"
                                            ? dispatchSessionLifecycle({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.frontmatter"
                                            ? dispatchSkillFrontmatter({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "name.clean"
                                            ? dispatchNameClean({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "datetime.tool"
                                            ? dispatchDatetimeTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "knowledge.filetype"
                                            ? dispatchKnowledgeFiletype({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "memory.tool"
                                            ? dispatchMemoryTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "file.tool"
                                            ? dispatchFileTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "code.runner"
                                            ? dispatchCodeRunner({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "research.tool"
                                            ? dispatchResearchTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "media.tool"
                                            ? dispatchMediaTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "plugin.tool"
                                            ? dispatchPluginTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "deep_research.tool"
                                            ? dispatchDeepResearchTool({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "builtin.wrapper"
                                            ? dispatchBuiltinWrapper({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "byte.format"
                                            ? dispatchByteFormat({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "csv.guard"
                                            ? dispatchCsvGuard({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "pkce.verifier"
                                            ? dispatchPkceVerifier({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "date.shape"
                                            ? dispatchDateShape({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "multipart.form"
                                            ? dispatchMultipartForm({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "canary.gate"
                                            ? dispatchCanaryGate({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "capacity.budget"
                                            ? dispatchCapacityBudget({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "disk.full"
                                            ? dispatchDiskFull({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "semver.judgement"
                                            ? dispatchSemver({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "dr.readiness"
                                            ? dispatchDrReadiness({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "causal.world"
                                            ? dispatchCausalWorld({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.scheduling"
                                            ? dispatchOfficeScheduling({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.meeting"
                                            ? dispatchOfficeMeeting({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.doc_comments"
                                            ? dispatchOfficeDocComments({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "life.study"
                                            ? dispatchLifeStudy({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "data.anomaly"
                                            ? dispatchDataAnomaly({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "data.report"
                                            ? dispatchDataReport({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "topo.sort"
                                            ? dispatchTopoSort({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "edge.readiness"
                                            ? dispatchEdgeReadiness({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "collab.edit"
                                            ? dispatchCollabEdit({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "adapter.catalog"
                                            ? dispatchAdapterCatalog({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "connections.status"
                                            ? dispatchConnectionsStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "computer.status"
                                            ? dispatchComputerStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.library"
                                            ? dispatchSkillLibrary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "data.market_intel"
                                            ? dispatchMarketIntel({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "security.phishing"
                                            ? dispatchPhishing({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "backup.path_rewrite"
                                            ? dispatchPathRewrite({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "memory.cli"
                                            ? dispatchMemoryCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.simultaneous"
                                            ? dispatchSimultaneous({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "support.draft"
                                            ? dispatchSupportDraft({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "email.rules"
                                            ? dispatchEmailRules({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "opinion.monitor"
                                            ? dispatchOpinionMonitor({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "contract.review"
                                            ? dispatchContractReview({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "social.queue"
                                            ? dispatchSocialQueue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "music.playlists"
                                            ? dispatchMusicPlaylists({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "agent.cli"
                                            ? dispatchAgentCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "skill.binding"
                                            ? dispatchSkillBinding({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "rss.subscription"
                                            ? dispatchRssSubscription({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "correction.rules"
                                            ? dispatchCorrectionRules({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "health.remind"
                                            ? dispatchHealthRemind({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "supplier.compare"
                                            ? dispatchSupplierCompare({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.report"
                                            ? dispatchIntelReport({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "model.registry"
                                            ? dispatchModelRegistry({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ai.distill_retrieval"
                                            ? dispatchAiDistillRetrieval({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "reasoning.chain_of_thought"
                                            ? dispatchReasoningChainOfThought({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "reasoning.deductive"
                                            ? dispatchReasoningDeductive({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "media.image_format"
                                            ? dispatchImageFormat({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "desktop.firewall"
                                            ? dispatchDesktopFirewall({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "desktop.about"
                                            ? dispatchDesktopAbout({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "music.metadata"
                                            ? dispatchAudioMetadata({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "music.midi"
                                            ? dispatchMidi({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.ingest_job"
                                            ? dispatchIngestJob({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.event_json_safe"
                                            ? dispatchEventJsonSafe({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.signal_coalesce"
                                            ? dispatchSignalCoalesce({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.kernels_registry_lookup"
                                            ? dispatchKernelsRegistryLookup({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.kernels_init_shutdown"
                                            ? dispatchKernelsInitShutdown({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.kernels_transition"
                                            ? dispatchKernelsTransition({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.kernels_drive_all"
                                            ? dispatchKernelsDriveAll({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.kernels_snapshot"
                                            ? dispatchKernelsSnapshot({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.kernels_lifecycle"
                                            ? dispatchKernelsLifecycle({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.alerts_list"
                                            ? dispatchAlertsList({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ops.owner_summary"
                                            ? dispatchOwnerSummary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "data.competitor_watch"
                                            ? dispatchCompetitorWatch({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.invoice_fields"
                                            ? dispatchInvoiceFields({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.recommend_intent"
                                            ? dispatchIntelRecommendIntent({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.evaluate_plan"
                                            ? dispatchIntelEvaluatePlan({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "context.budget"
                                            ? dispatchContextBudget({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.decision"
                                            ? dispatchIntelDecision({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "duration.value"
                                            ? dispatchDurationValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "pitch.value"
                                            ? dispatchPitchValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "timbre.value"
                                            ? dispatchTimbreValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "rate.value"
                                            ? dispatchRateValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "delivery.value"
                                            ? dispatchDeliveryValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "callback.value"
                                            ? dispatchCallbackValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "price.value"
                                            ? dispatchPriceValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                            : method === "speech.value"
                                              ? dispatchSpeechValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "voice.value"
                                              ? dispatchVoiceValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "budget.value"
                                              ? dispatchBudgetValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "cost.value"
                                              ? dispatchCostValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "checkpoint.value"
                                              ? dispatchCheckpointValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "usage.value"
                                              ? dispatchUsageValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "remote.value"
                                              ? dispatchRemoteValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                            : method === "circuit.value"
                                              ? dispatchCircuitValue({
                                                  space_id: params.space_id as string,
                                                  method: params.op as string,
                                                  params: params.payload as Record<string, unknown>,
                                                })
                                          : method === "warning.value"
                                            ? dispatchWarningValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "volume.value"
                                            ? dispatchVolumeValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "bool.value"
                                            ? dispatchBoolValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "count.value"
                                            ? dispatchCountValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "size.value"
                                            ? dispatchSizeValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "ratio.value"
                                            ? dispatchRatioValue({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "money.amount"
                                            ? dispatchMoneyAmount({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "list.pagination"
                                            ? dispatchPagination({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "security.expiry"
                                            ? dispatchExpiry({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "pool.bounds"
                                            ? dispatchPoolBounds({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "error.detail"
                                            ? dispatchErrorDetail({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "security.acl"
                                            ? dispatchAcl({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "security.totp"
                                            ? dispatchTotp({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "tech.api_debug"
                                            ? dispatchApiDebug({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "tech.db_guard"
                                            ? dispatchDbGuard({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "money.time"
                                            ? dispatchMoneyTime({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "space.legacy_claim"
                                            ? dispatchGlobalLegacy({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "security.upload_scan"
                                            ? dispatchUploadScan({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "calendar.store"
                                            ? dispatchCalendarStore({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.esign"
                                            ? dispatchOfficeEsign({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "life.household"
                                            ? dispatchLifeHousehold({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "life.shopping"
                                            ? dispatchLifeShopping({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "life.trips"
                                            ? dispatchLifeTrips({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "cost_routing.grade"
                                            ? dispatchCostRouting({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "avatar_id.validate"
                                            ? dispatchAvatarId({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "desktop.no_window_flags"
                                            ? dispatchNoWindowFlags({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "listeners.remove"
                                            ? dispatchListenerRemove({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "alerts.sinks"
                                            ? dispatchAlertSinks({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "gateway.stop_log"
                                            ? dispatchStopLog({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "window.icon"
                                            ? dispatchWindowIcon({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "tray.icons"
                                            ? dispatchTrayIcons({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "upgrade.version"
                                            ? dispatchUpgradeVersion({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "html.text"
                                            ? dispatchHtmlText({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "link.header"
                                            ? dispatchLinkHeader({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "web.extract"
                                            ? dispatchWebExtract({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "center.status"
                                            ? dispatchCenterStatus({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "iso.time"
                                            ? dispatchIsoTime({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "artifacts.cli"
                                            ? dispatchArtifactsCli({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "search.tokens"
                                            ? dispatchSearchTokens({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.correction"
                                            ? dispatchCorrection({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "build.info"
                                            ? dispatchBuildInfo({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "dependency.probe"
                                            ? dispatchDependencyProbe({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "sqlite.no_mmap"
                                            ? dispatchSqliteNoMmap({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "process.pid_probe"
                                            ? dispatchPidProbe({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "system.metrics"
                                            ? dispatchSystemMetrics({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "hooks.dead_letter"
                                            ? dispatchDeadLetter({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "stats.percentile"
                                            ? dispatchPercentile({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "batch.chunked"
                                            ? dispatchChunking({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "window.sliding"
                                            ? dispatchWindowing({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "archive.dated"
                                            ? dispatchDatedArchive({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "text.decode"
                                            ? dispatchTextDecode({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "life.care"
                                            ? dispatchLifeCare({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.turns"
                                            ? dispatchVoiceTurns({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "office.business_card"
                                            ? dispatchBusinessCard({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "survey.analysis"
                                            ? dispatchSurveyAnalysis({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "feature.flags"
                                            ? dispatchFeatureFlags({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "text.table"
                                            ? dispatchTextTable({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "upload.resumable"
                                            ? dispatchResumableUpload({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "media.image_batch"
                                            ? dispatchImageBatch({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "intel.graph_summary"
                                            ? dispatchGraphSummary({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "activity.rows"
                                            ? dispatchActivityRows({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "team.reconcile"
                                            ? dispatchTeamReconcile({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "brand.judgement"
                                            ? dispatchBrand({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.vad"
                                            ? dispatchVad({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "voice.stt"
                                            ? dispatchStt({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "task.priority"
                                            ? dispatchTaskPriority({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "reminder.settings"
                                            ? dispatchReminderSettings({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "scheduler.daily_run"
                                            ? dispatchDailyRun({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "scheduler.interval_chain"
                                            ? dispatchIntervalChain({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
                                          : method === "scheduler.tick_trigger"
                                            ? dispatchTickTrigger({
                                                space_id: params.space_id as string,
                                                method: params.op as string,
                                                params: params.payload as Record<string, unknown>,
                                              })
              : dispatchSecurity({
                  space_id: params.space_id as string,
                  method: params.op as string,
                  params: params.payload as Record<string, unknown>,
                });
        return { outcome: outcome as Record<string, unknown> };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        const reason = (error as { reason?: string }).reason;
        throw new RpcError(
          "CONTRACT_INVALID",
          reason ? `${name}[${reason}]: ${message}` : `${name}: ${message}`,
          400,
        );
      }
    }
    case "runtime.agent": {
      // Space layer (final): signed envelope space must match params
      // space exactly; dispatchRuntime re-checks and applies the
      // state-write/delegation/credential/approval guards before the
      // unwired agent.step refusal (503, preserved, never faked).
      if (!envelopeSpaceId || envelopeSpaceId !== params.space_id) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      try {
        const outcome = dispatchRuntime({
          space_id: params.space_id as string,
          method: params.op as string,
          params: params.payload as Record<string, unknown>,
        }, envelopeSpaceId);
        return { outcome };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        const reason = (error as { reason?: string }).reason;
        const status = (error as { status?: number }).status ?? 400;
        const code = (error as { code?: string }).code;
        throw new RpcError(
          code === "SIDECAR_UNAVAILABLE"
            ? "SIDECAR_UNAVAILABLE" : "CONTRACT_INVALID",
          reason ? `${name}[${reason}]: ${message}` : `${name}: ${message}`,
          status,
        );
      }
    }
    case "computer.lease":
    case "approval.validate": {
      // Space layer (final): signed envelope space must match params space.
      if (!envelopeSpaceId || envelopeSpaceId !== params.space_id) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      try {
        const request = {
          space_id: params.space_id as string,
          method: params.op as string,
          params: params.payload as Record<string, unknown>,
        };
        const outcome = method === "computer.lease"
          ? dispatchComputerLease(request)
          : dispatchApprovalValidate(request);
        return { outcome: outcome as Record<string, unknown> };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        const reason = (error as { reason?: string }).reason;
        throw new RpcError(
          "CONTRACT_INVALID",
          reason ? `${name}[${reason}]: ${message}` : `${name}: ${message}`,
          400,
        );
      }
    }
    case "system.idle_sweep": {
      // System op: sweeps idle leases across Spaces, so it must not
      // claim a Space; the signed envelope is the supervisor's own.
      if (envelopeSpaceId) {
        throw new RpcError(
          "CONTRACT_INVALID", "system.idle_sweep carries no space", 403);
      }
      try {
        const outcome = dispatchComputerLease({
          method: "lease_idle_sweep",
          params: params.payload as Record<string, unknown>,
        });
        return { outcome: outcome as Record<string, unknown> };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        throw new RpcError("CONTRACT_INVALID", `${name}: ${message}`, 400);
      }
    }
    case "system.lease_pure": {
      if (envelopeSpaceId) {
        throw new RpcError(
          "CONTRACT_INVALID", "system.lease_pure carries no space", 403);
      }
      const op = params.op as string;
      if (op !== "lease_damage_recovery" && op !== "lease_abandoned_claim") {
        throw new RpcError(
          "CONTRACT_INVALID", `system.lease_pure op not allowed: ${op}`, 403);
      }
      try {
        const outcome = dispatchComputerLease({
          method: op,
          params: params.payload as Record<string, unknown>,
        });
        return { outcome: outcome as Record<string, unknown> };
      } catch (error) {
        const name = error instanceof Error ? error.name : "Error";
        const message = error instanceof Error ? error.message : String(error);
        throw new RpcError("CONTRACT_INVALID", `${name}: ${message}`, 400);
      }
    }
    case "job.execute": {
      // Absorbed B-15 job surface: a Space claimed in the job
      // envelope must be carried in the signed envelope and match
      // it (same guard as the payload-space ops); a signed envelope
      // Space with no matching job Space also fails closed.
      // Spaceless jobs stay spaceless (Space layer proper is added
      // later; mismatch already fails closed).
      if ((params.space_id || envelopeSpaceId) &&
          envelopeSpaceId !== params.space_id) {
        throw new RpcError("CONTRACT_INVALID", "space mismatch", 403);
      }
      return executeJob(params);
    }
    case "shutdown":
      return { status: "shutting_down" };
    default:
      throw new RpcError("METHOD_UNKNOWN", `unknown method '${method}'`, 404);
  }
}

// Boot line bound: the supervisor's one JSON line is ~120 bytes.
// readline buffered a newline-less stdin flood whole in memory
// (30MB in -> ~148MB RSS, never fatal), and kept buffering
// post-boot lines the same way beside the running server. Read
// the first line with a hard cap instead; after boot, stdin is
// discarded and only EOF (parent death) matters.
const BOOT_LINE_MAX_BYTES = 16_384;
let stdinEnded = false;
let onStdinEof: (() => void) | undefined;
process.stdin.once("end", () => {
  stdinEnded = true;
  onStdinEof?.();
});

function readBootLine(): Promise<string> {
  return new Promise((resolve) => {
    let buffered = Buffer.alloc(0);
    const cleanup = (): void => {
      process.stdin.off("data", onData);
    };
    const onData = (chunk: Buffer): void => {
      buffered = Buffer.concat([buffered, chunk]);
      const newline = buffered.indexOf(0x0a);
      if (newline >= 0) {
        if (newline > BOOT_LINE_MAX_BYTES) {
          fatal("CONTRACT_INVALID", "boot config line exceeds size limit");
        }
        cleanup();
        resolve(
          buffered.subarray(0, newline).toString("utf8").replace(/\r$/, ""),
        );
        return;
      }
      if (buffered.length > BOOT_LINE_MAX_BYTES) {
        fatal("CONTRACT_INVALID", "boot config line exceeds size limit");
      }
    };
    process.stdin.on("data", onData);
    process.stdin.once("end", () => {
      cleanup();
      resolve(buffered.toString("utf8").replace(/\r$/, ""));
    });
    if (stdinEnded) {
      cleanup();
      resolve("");
    }
  });
}

async function main(): Promise<void> {
  if (!isSupportedNodeVersion(process.version)) {
    fatal(
      "NODE_VERSION_UNSUPPORTED",
      `Node >=24.16.0,<25 required (bundled pin 24.24.0), found ${process.version}`,
    );
  }

  const firstLine = await readBootLine();
  if (!firstLine) {
    fatal("AUTH_TOKEN_MISSING", "boot config line never arrived on stdin");
  }
  const config = parseBootConfig(firstLine);
  const token = config.token;

  const server = createServer((req, res) => {
    void handleRequest(req, res).catch((error: unknown) => {
      logDiagnostic("unhandled_request_error", {
        name: error instanceof Error ? error.name : "unknown",
      });
      if (!res.headersSent) {
        sendError(
          res,
          token,
          "unknown",
          new RpcError("INTERNAL", "internal sidecar error", 500, true),
        );
      } else {
        res.destroy();
      }
    });
  });
  server.headersTimeout = 5_000;
  server.requestTimeout = 15_000;
  server.keepAliveTimeout = 5_000;
  // Connection bound with idle eviction, not maxConnections:
  // that cap destroys the newcomer, so 64 unauthenticated
  // idle/slow-body loopback sockets starved the signed health
  // probe and the watchdog killed the healthy sidecar into
  // restart-budget exhaustion. Past the soft cap a newcomer
  // evicts the oldest socket that has not yet presented a valid
  // signature, else the oldest authenticated socket with no
  // request in flight (128 completed-health keep-alive sockets
  // sitting idle filled the hard cap and reset the next health
  // probe the same way); authenticated in-flight work is never
  // evicted, and a hard cap still bounds file descriptors when
  // every socket is authenticated and busy (the supervisor
  // queues its own calls at 48, so legitimate authenticated
  // concurrency stays far below it).
  const MAX_CONNECTIONS_SOFT = 64;
  const MAX_CONNECTIONS_HARD = 128;
  const connections = new Map<
    Socket, { authenticated: boolean; inFlight: number }>();
  server.on("connection", (socket: Socket) => {
    connections.set(socket, { authenticated: false, inFlight: 0 });
    socket.once("close", () => connections.delete(socket));
    if (connections.size <= MAX_CONNECTIONS_SOFT) return;
    let evicted = false;
    for (const pass of [0, 1]) {
      for (const [other, info] of connections) {
        if (other === socket) continue;
        const evictable = pass === 0
          ? !info.authenticated
          : info.inFlight === 0;
        if (evictable) {
          connections.delete(other);
          other.destroy();
          evicted = true;
          break;
        }
      }
      if (evicted) break;
    }
    if (connections.size > MAX_CONNECTIONS_HARD) {
      connections.delete(socket);
      socket.destroy();
    }
  });

  let shutdownTimer: NodeJS.Timeout | undefined;
  const gracefulShutdown = (reason: string): void => {
    if (shuttingDown) return;
    shuttingDown = true;
    logDiagnostic("shutdown", { reason });
    server.close(() => process.exit(0));
    server.closeIdleConnections();
    // Drain in-flight work briefly, then force-close what remains.
    shutdownTimer = setTimeout(() => {
      server.closeAllConnections();
      process.exit(0);
    }, 3_000);
    shutdownTimer.unref();
  };

  onStdinEof = () => gracefulShutdown("stdin_eof");
  if (stdinEnded) gracefulShutdown("stdin_eof");
  process.on("SIGTERM", () => gracefulShutdown("sigterm"));
  process.on("SIGINT", () => gracefulShutdown("sigint"));
  process.on("uncaughtException", (error: Error) => {
    logDiagnostic("uncaught_exception", { name: error.name });
    process.exit(1);
  });
  process.on("unhandledRejection", () => {
    logDiagnostic("unhandled_rejection");
    process.exit(1);
  });

  async function handleRequest(
    req: IncomingMessage,
    res: ServerResponse,
  ): Promise<void> {
    inFlight += 1;
    const socketInfo = connections.get(req.socket);
    if (socketInfo) socketInfo.inFlight += 1;
    let requestId = "unknown";
    try {
      if (!isLoopbackAddress(req.socket.remoteAddress)) {
        throw new RpcError(
          "NETWORK_NON_LOOPBACK",
          "only loopback clients are accepted",
          403,
        );
      }
      if (req.method !== "POST" || req.url !== RPC_PATH) {
        throw new RpcError("METHOD_UNKNOWN", "only POST /rpc is served", 404);
      }
      const contentType = req.headers["content-type"] ?? "";
      // Exact media type: a prefix check let application/jsonx
      // (and any json-prefixed type) through the contract gate.
      const mediaType = contentType.split(";")[0].trim().toLowerCase();
      if (mediaType !== "application/json") {
        throw new RpcError(
          "CONTRACT_INVALID",
          "Content-Type must be application/json",
          415,
        );
      }
      const declaredLength = Number(req.headers["content-length"]);
      if (Number.isInteger(declaredLength) &&
          declaredLength > MAX_BODY_BYTES) {
        // Refuse before buffering a body that can never be
        // accepted; the catch flushes the signed 413, then
        // closes the unread-body socket.
        throw new RpcError(
          "REQUEST_TOO_LARGE", "request body exceeds limit", 413);
      }
      const body = await readBody(req);
      let envelope: Record<string, unknown>;
      try {
        envelope = JSON.parse(body.toString("utf8")) as Record<string, unknown>;
      } catch {
        throw new RpcError("CONTRACT_INVALID", "request is not valid JSON", 400);
      }
      if (typeof envelope !== "object" || envelope === null ||
          Array.isArray(envelope)) {
        // `null` crashed on envelope.id into a signed 500 INTERNAL
        // retryable; every non-object body is the same honest 400.
        throw new RpcError(
          "CONTRACT_INVALID", "request envelope must be a JSON object", 400);
      }
      // Adopt the id for error responses only inside the schema
      // bound: an unauthenticated huge id was echoed whole in the
      // signed error body (amplification + chosen-id signing).
      if (typeof envelope.id === "string" &&
          envelope.id.length >= 1 && envelope.id.length <= 128) {
        requestId = envelope.id;
      }
      validate(REQUEST_ENVELOPE_SCHEMA, envelope);
      const timestampMs = envelope.timestamp_ms as number;
      const nonce = envelope.nonce as string;
      const now = Date.now();
      if (Math.abs(now - timestampMs) > TIMESTAMP_WINDOW_MS) {
        throw new RpcError(
          "AUTH_TIMESTAMP_SKEW",
          "request timestamp outside acceptance window",
          401,
        );
      }
      const signature = req.headers[SIGNATURE_HEADER];
      if (
        !verifyRequestSignature(
          token,
          body,
          timestampMs,
          nonce,
          typeof signature === "string" ? signature : undefined,
        )
      ) {
        throw new RpcError(
          "AUTH_SIGNATURE_INVALID",
          "request signature verification failed",
          401,
        );
      }
      const connection = connections.get(req.socket);
      if (connection) connection.authenticated = true;
      const method = envelope.method as string;
      // Idempotent control reads are exempt from the replay
      // cache: replaying a captured health/handshake request
      // yields only the same read-only answer, while recording
      // them let decision traffic saturate the cache and
      // starve the watchdog probe (and the probes themselves
      // consumed cache). Signature and timestamp above are
      // still verified; every other method keeps full replay
      // protection, shutdown included.
      if (method !== "health" && method !== "handshake") {
        pruneReplayCache(now);
        const seenExpiry = replayCache.get(nonce);
        if (seenExpiry !== undefined && seenExpiry >= now) {
          throw new RpcError(
            "AUTH_REPLAY", "request nonce already used", 409);
        }
        if (replayCache.size >= REPLAY_CACHE_MAX) {
          pruneReplayCache(now, true);
        }
        if (replayCache.size >= REPLAY_CACHE_MAX) {
          throw new RpcError(
            "AUTH_REPLAY",
            "replay cache saturated; retry shortly",
            503,
            true,
          );
        }
        // Retain exactly until the timestamp leaves the
        // acceptance window: a replay after that instant fails
        // the timestamp check anyway, so the old now+2*window
        // retention only doubled saturation pressure.
        replayCache.set(nonce, timestampMs + TIMESTAMP_WINDOW_MS);
      }

      if (FORBIDDEN_STATE_WRITE_METHODS.has(method)) {
        throw new RpcError(
          "METHOD_UNKNOWN",
          `state-write method '${method}' is not in the dual-engine ` +
            "contract: task/session/approval truth lives only in " +
            "the Python main engine (anti double-write)",
          403);
      }
      // Own-property lookup: a prototype-chain key resolved to a
      // truthy non-schema and crashed the handler into 500 instead
      // of 404 unknown. (Key name kept out of this comment: the
      // staging dynamic-code gate scans comments too.)
      const schema = Object.hasOwn(METHOD_SCHEMAS, method)
        ? METHOD_SCHEMAS[method] : undefined;
      if (!schema) {
        throw new RpcError("METHOD_UNKNOWN", `unknown method '${method}'`, 404);
      }
      const params = envelope.params as Record<string, unknown>;
      validate(schema.params, params, "$.params");
      const result = await dispatch(method, params, req, envelope.space_id as string | undefined);
      if (result === null) return; // client cancelled mid-flight
      validate(schema.result, result, "$.result");
      sendJson(res, token, requestId, 200, {
        protocol: PROTOCOL_VERSION,
        id: requestId,
        ok: true,
        result,
      });
      if (method === "shutdown") {
        setImmediate(() => gracefulShutdown("rpc_shutdown"));
      }
    } catch (error) {
      if (error instanceof RpcError) {
        if (!res.headersSent && !res.destroyed) {
          sendError(res, token, requestId, error);
          if (!req.complete) {
            // The body was not fully read (oversize, or an
            // early contract error): flush the signed error
            // first, then close the socket gracefully so unread
            // body bytes cannot reset the response away. A
            // bounded destroy reaps clients that never close.
            res.once("finish", () => {
              req.socket.end();
              const reap = setTimeout(() => req.socket.destroy(), 1_000);
              reap.unref();
            });
          }
        }
      } else {
        throw error;
      }
    } finally {
      inFlight -= 1;
      if (socketInfo) socketInfo.inFlight -= 1;
    }
  }

  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(config.port, config.host, () => resolve());
  }).catch((error: Error) => {
    fatal("SIDECAR_STARTUP_FAILED", `listen failed: ${error.message}`);
  });

  const address = server.address();
  if (address === null || typeof address === "string") {
    fatal("SIDECAR_STARTUP_FAILED", "server has no bound address");
  }
  process.stdout.write(
    JSON.stringify({
      event: "ready",
      host: config.host,
      port: (address as { port: number }).port,
      pid: process.pid,
      protocol: PROTOCOL_VERSION,
      sidecar_version: SIDECAR_VERSION,
      node_version: process.version,
    }) + "\n",
  );
}

void main();
