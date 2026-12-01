<template>
  <div class="app-wrapper">
    <ApplicationShell :active-menu="activeMenu" @select-menu="activeMenu = $event" @open-settings="showSettings = true">
      <main class="content">
        <div v-show="activeMenu === 'config'" class="config-view">
          <LlmProjectConfigPanel
            :config="llmConfig"
            :selected-config="selectedConfig"
            :saved-configs="savedConfigs"
            :api-key-saved="apiKeySaved"
            :testing="testing"
            :operator-name="operatorName"
            :abbr-max-len-min="ABBR_MAX_LEN_MIN"
            :abbr-max-len-max="ABBR_MAX_LEN_MAX"
            @set-default="setAsDefault"
            @save-config="saveCurrentLlmConfig"
            @save-as="showSaveAsDialog"
            @delete-config="deleteConfig"
            @update:selected-config="selectedConfig = $event"
            @reset-api-key="resetApiKey"
            @test="testConnection"
            @save-project="saveProjectConfig"
            @update:operator-name="operatorName = $event"
          />
          <DbConnectionsPanel
            :connections="dbConnections"
            :testing-id="testingDbConnectionId"
            :format-db-type="formatDbType"
            @refresh="loadDbConnections"
            @create="showDbConnectionDialog()"
            @test="testDbConnection"
            @edit="showDbConnectionDialog"
            @delete="deleteDbConnection"
          />
        </div>
        <PromptSegmentsView
          v-if="activeMenu === 'standards'"
          :segments="promptSegments"
          :selected-segment="selectedPromptSegment"
          :loading="promptSegmentsLoading"
          :saving="promptSegmentsSaving"
          :saving-map="promptSegmentSavingMap"
          :resetting-map="promptSegmentResettingMap"
          :migration-notice="promptSegmentsMigrationNotice"
          :auto-context-details="selectedPromptAutoContextDetails"
          :system-preview="renderedSelectedPromptSystemPreview"
          :user-preview="renderedSelectedPromptUserPreview"
          :format-title="formatPromptSegmentTitle"
          @refresh="loadPromptSegments"
          @reset-all="resetPromptSegments"
          @save-all="savePromptSegments"
          @select="selectPromptSegment"
          @reset-one="resetPromptSegment"
          @save-one="savePromptSegment"
          @update-guidance="selectedPromptSegment && (selectedPromptSegment.guidance = $event)"
        />

        <SingleTableGenerationWorkbench
          v-show="activeMenu === 'ddl'"
          :root-match-priority="rootMatchPriority"
          :db-type="dbType"
          :enable-validation="enableValidation"
          :description="description"
          :generated-sql="generatedSQL"
          :generating="generating"
          :generate-duration="generateDuration"
          :current-duration="currentDuration"
          :new-roots="singleNewRoots"
          :format-duration="formatDuration"
          :highlight-sql="highlightSQL"
          @update:root-match-priority="rootMatchPriority = $event"
          @update:db-type="dbType = $event"
          @update:enable-validation="enableValidation = $event"
          @update:description="description = $event"
          @generate="generateDDL"
          @save-roots="saveSingleNewRoots"
          @copy="copySQL"
        />

        <div v-if="activeMenu === 'batch'" class="batch-view workbench-page">
          <BatchGenerationControls
            :generation-mode="generationMode"
            :description="description"
            :batch-generating="batchGenerating"
            :batch-file-name="batchFileName"
            :parsed-batch-tables="parsedBatchTables"
            :batch-db-type="batchDbType"
            :batch-root-priority="batchRootPriority"
            :batch-cut-mode="batchCutMode"
            :batch-enable-validation="batchEnableValidation"
            :batch-max-workers="batchMaxWorkers"
            :identifier-case="identifierCase"
            :identifier-case-options="identifierCaseOptions"
            :api-key="llmConfig.apiKey"
            :has-batch-file="Boolean(batchFile)"
            @update:generation-mode="generationMode = $event"
            @update:description="description = $event"
            @update:batch-db-type="batchDbType = $event"
            @update:batch-root-priority="batchRootPriority = $event"
            @update:batch-cut-mode="batchCutMode = $event"
            @update:batch-enable-validation="batchEnableValidation = $event"
            @update:batch-max-workers="batchMaxWorkers = $event"
            @update:identifier-case="identifierCase = $event"
            @file-change="handleBatchFileChange"
            @download-template="downloadBatchTemplate"
            @start="startGenerate"
            @cancel="cancelBatchTask"
          />
          <BatchGenerationProgress
            :batch-generating="batchGenerating"
            :batch-result="batchResult"
            :batch-progress="batchProgress"
            :batch-progress-percent="batchProgressPercent"
            :generation-milestones="generationMilestones"
            :field-progress="fieldProgress"
            :field-progress-available="fieldProgressAvailable"
            :field-progress-percent="fieldProgressPercent"
            :field-stats="fieldStats"
            :field-stats-available="fieldStatsAvailable"
          />
          <BatchGenerationResult
            :batch-result="batchResult"
            :batch-new-roots="batchNewRoots"
            :filtered-batch-new-roots="filteredBatchNewRoots"
            :show-violations="showViolations"
            :batch-new-root-search-query="batchNewRootSearchQuery"
            :highlight-sql="highlightSQL"
            @copy="copyBatchDDL"
            @download="downloadBatchDDL"
            @toggle-violations="showViolations = !showViolations"
            @update:batch-new-root-search-query="batchNewRootSearchQuery = $event"
            @save-roots="saveBatchNewRoots"
          />
        </div>

        <HistoryListView
          v-if="activeMenu === 'history'"
          :history-list="historyList"
          :loading="historyLoading"
          :format-description="formatHistoryDescription"
          :format-db-type="formatDbType"
          :format-root-priority="formatRootPriority"
          :format-timestamp="formatTimestamp"
          @refresh="loadHistory"
          @clear="clearAllHistory"
          @view="viewHistoryDDL"
          @download="downloadHistoryDDL"
          @delete="deleteHistoryRecord"
          @execute="showExecuteDialog"
        />
        <GovernanceWorkbench
          v-if="activeMenu === 'governance'"
          :governance-running="governanceRunning"
          :governance-candidates="governanceCandidates"
          :governance-status-text="governanceStatusText"
          :governance-stats="governanceStats"
          :governance-elapsed-text="governanceElapsedText"
          :governance-detail-text="governanceDetailText"
          :governance-milestone-titles="governanceMilestoneTitles"
          :governance-active-step="governanceActiveStep"
          :standard-roots="standardRoots"
          :historical-roots="historicalRoots"
          :filtered-historical-roots="filteredHistoricalRoots"
          :standard-root-search-query="standardRootSearchQuery"
          :filtered-standard-roots="filteredStandardRoots"
          @run="runGovernance"
          @apply="applyGovernance"
          @refresh="loadGovernanceData"
          @save-historical="saveHistoricalRoots"
          @add-root="showAddRootDialog"
          @clear-historical="clearHistoricalRoots"
          @edit-historical="editHistoricalRoot"
          @remove-historical="removeHistoricalRoot"
          @update:standard-root-search-query="standardRootSearchQuery = $event"
          @import-standard="handleStandardRootsImportFileChange"
          @export-standard="exportStandardRootsToExcel"
          @edit-standard="editStandardRoot"
          @remove-standard="removeStandardRoot"
          @show-history="showStandardRootHistory"
        />
      </main>
    </ApplicationShell>

    <HistoryDialogs
      :history-view-visible="historyViewDialog"
      :history-title="currentHistoryTitle"
      :history-ddl="currentHistoryDDL"
      :history-record="currentHistoryRecord"
      :execute-visible="executeDialogVisible"
      :execute-record="executeRecord"
      :selected-connection-id="selectedExecuteConnectionId"
      :matched-connections="matchedExecuteConnections"
      :statement-count="executeStatementCount"
      :executing="executingHistoryDDL"
      :format-timestamp="formatTimestamp"
      :format-db-type="formatDbType"
      :highlight-sql="highlightSQL"
      @update:history-view-visible="historyViewDialog = $event"
      @update:execute-visible="executeDialogVisible = $event"
      @update:selected-connection-id="selectedExecuteConnectionId = $event"
      @copy="copyAllDDL"
      @open-execute="showExecuteDialog"
      @execute="executeHistoryDDL"
    />

    <ConfigDialogs
      :save-visible="saveDialogVisible"
      :save-form="saveForm"
      :connection-visible="dbConnectionDialogVisible"
      :connection-form="dbConnectionForm"
      @update:save-visible="saveDialogVisible = $event"
      @update:connection-visible="dbConnectionDialogVisible = $event"
      @save-llm="saveLlmConfigAs"
      @save-connection="saveDbConnection"
    />
    <RootCatalogDialogs
      :historical-edit-visible="editRootDialogVisible"
      :historical-root="editingRoot"
      :standard-edit-visible="standardRootEditDialogVisible"
      :standard-root="editingStandardRoot"
      :history-visible="standardRootHistoryDialogVisible"
      :history-title="currentStandardRootTitle"
      :history="currentStandardRootHistory"
      :format-snapshot="formatRootSnapshot"
      :add-visible="addRootDialogVisible"
      :add-form="addRootForm"
      @update:historical-edit-visible="editRootDialogVisible = $event"
      @update:standard-edit-visible="standardRootEditDialogVisible = $event"
      @update:history-visible="standardRootHistoryDialogVisible = $event"
      @update:add-visible="addRootDialogVisible = $event"
      @save-historical="saveHistoricalRootEdit"
      @save-standard="saveStandardRootEdit"
      @add-root="addRoot"
    />
  </div>
</template>

<script setup>
import { defineAsyncComponent } from 'vue'
import ApplicationShell from './modules/shell/ApplicationShell.vue'
import './styles/app-shell.css'
import { useWorkspaceApp } from './composables/useWorkspaceApp'

const HistoryListView = defineAsyncComponent(() => import('./modules/history/HistoryListView.vue'))
const HistoryDialogs = defineAsyncComponent(() => import('./modules/history/HistoryDialogs.vue'))
const PromptSegmentsView = defineAsyncComponent(() => import('./modules/standards/PromptSegmentsView.vue'))
const DbConnectionsPanel = defineAsyncComponent(() => import('./modules/config/DbConnectionsPanel.vue'))
const LlmProjectConfigPanel = defineAsyncComponent(() => import('./modules/config/LlmProjectConfigPanel.vue'))
const ConfigDialogs = defineAsyncComponent(() => import('./modules/config/ConfigDialogs.vue'))
const BatchGenerationControls = defineAsyncComponent(() => import('./modules/generation/BatchGenerationControls.vue'))
const BatchGenerationProgress = defineAsyncComponent(() => import('./modules/generation/BatchGenerationProgress.vue'))
const BatchGenerationResult = defineAsyncComponent(() => import('./modules/generation/BatchGenerationResult.vue'))
const SingleTableGenerationWorkbench = defineAsyncComponent(() => import('./modules/generation/SingleTableGenerationWorkbench.vue'))
const GovernanceWorkbench = defineAsyncComponent(() => import('./modules/governance/GovernanceWorkbench.vue'))
const RootCatalogDialogs = defineAsyncComponent(() => import('./modules/governance/RootCatalogDialogs.vue'))

const {
  formatRootSnapshot,
  encodeKey,
  decodeKey,
  DEFAULT_PROMPT,
  activeMenu,
  ABBR_MAX_LEN_MIN,
  ABBR_MAX_LEN_MAX,
  normalizeAbbrMaxLen,
  llmConfig,
  wordRootsTab,
  wordRootsText,
  wordRootsFileName,
  parsedWordRoots,
  wordRootsUpload,
  wordRootsFile,
  standardsTab,
  standardsText,
  standardsViewTab,
  standardsContent,
  standardsList,
  currentStandardId,
  promptSegments,
  activePromptSegments,
  promptSegmentsLoading,
  promptSegmentsSaving,
  promptSegmentSavingMap,
  promptSegmentResettingMap,
  promptSegmentsMigrationNotice,
  selectedPromptSegmentKey,
  selectedPromptSegment,
  promptPreviewPlaceholderPattern,
  buildPromptModeConstraintText,
  buildPromptRootReuseText,
  buildPromptRootModeBlock,
  buildPreviewTableValidationRules,
  buildPreviewFieldValidationRules,
  resolvePromptPreviewRuntimeConfig,
  normalizeIdentifierCase,
  applyIdentifierCase,
  buildIdentifierCaseRule,
  buildPreviewSystemPromptText,
  buildPreviewTableFormat,
  buildPreviewTableNameExample,
  buildPreviewRootLines,
  buildPreviewRootList,
  buildPreviewRootsToProcessText,
  buildPromptPreviewContext,
  buildPromptAutoContextSummary,
  renderPromptPreview,
  renderedSelectedPromptSystemPreview,
  renderedSelectedPromptUserPreview,
  selectedPromptAutoContextDetails,
  formatPromptSegmentTitle,
  batchFile,
  batchFileName,
  generationMode,
  batchDbType,
  batchRootPriority,
  batchCutMode,
  batchEnableValidation,
  batchMaxWorkers,
  identifierCase,
  identifierCaseOptions,
  parsedBatchTables,
  showViolations,
  fieldStatsAvailable,
  fieldProgressAvailable,
  fieldProgressPercent,
  defaultGenerationMilestoneTitles,
  buildCompletedGenerationMilestones,
  generationMilestones,
  governanceProgressInterval,
  governanceServerProgressInterval,
  historyList,
  historyLoading,
  historyViewDialog,
  currentHistoryDDL,
  currentHistoryTitle,
  currentHistoryRecord,
  rootMatchPriority,
  dbType,
  enableValidation,
  description,
  generatedSQL,
  generating,
  generateStartTime,
  generateDuration,
  currentDuration,
  timerInterval,
  singleNewRoots,
  standardRoots,
  historicalRoots,
  governanceCandidates,
  governanceRunning,
  governanceTaskId,
  governanceActiveStep,
  governanceStatusText,
  governanceDetailText,
  governanceStartedAt,
  governanceElapsedMs,
  governanceStats,
  rootSearchQuery,
  standardRootSearchQuery,
  batchNewRootSearchQuery,
  editRootDialogVisible,
  editHistoricalRootIndex,
  standardRootEditDialogVisible,
  standardRootHistoryDialogVisible,
  editingStandardRootId,
  currentStandardRootTitle,
  currentStandardRootHistory,
  editingRoot,
  editingStandardRoot,
  governanceProgressVisible,
  governanceProgressPercent,
  governanceElapsedText,
  governanceMilestoneTitles,
  filteredHistoricalRoots,
  filteredStandardRoots,
  filteredBatchNewRoots,
  executeDialogVisible,
  executeRecord,
  selectedExecuteConnectionId,
  executingHistoryDDL,
  matchedExecuteConnections,
  executeStatementCount,
  addRootDialogVisible,
  addRootTarget,
  addRootForm,
  formatDuration,
  highlightSQL,
  formatHistoryRoots,
  estimatePreparedHistoricalRoots,
  buildStandardRootIndexes,
  estimateGovernanceFilterStats,
  stopGovernanceHeartbeat,
  startGovernanceHeartbeat,
  applyGovernanceProgress,
  startGovernanceProgressPolling,
  parseWordRootsTextInput,
  downloadTemplate,
  handleWordRootsFileChange,
  parseWordRootsFile,
  previewWordRootsInput,
  saveWordRoots,
  saveStandardRoots,
  clearWordRootsFile,
  loadStandards,
  selectStandard,
  createNewStandard,
  editStandard,
  deleteStandard,
  toggleStandardActive,
  saveStandards,
  loadPromptSegments,
  savePromptSegments,
  savePromptSegment,
  resetPromptSegments,
  resetPromptSegment,
  selectPromptSegment,
  handleBatchFileChange,
  downloadBatchTemplate,
  startTextGenerate,
  handleStandardRootsImportFileChange,
  exportStandardRootsToExcel,
  startBatchGenerate,
  startGenerate,
  copyBatchDDL,
  downloadBatchDDL,
  validateRootItem,
  saveBatchNewRoots,
  saveSingleNewRoots,
  loadHistory,
  formatTimestamp,
  formatDbType,
  formatRootPriority,
  formatHistoryDescription,
  viewHistoryDDL,
  showExecuteDialog,
  refreshCurrentHistoryRecord,
  executeHistoryDDL,
  copyAllDDL,
  downloadHistoryDDL,
  deleteHistoryRecord,
  clearAllHistory,
  renderMarkdown,
  processLists,
  processTables,
  extractRootArray,
  loadGovernanceData,
  runGovernance,
  applyGovernance,
  loadHistoricalRoots,
  showAddRootDialog,
  addRoot,
  saveHistoricalRoots,
  removeHistoricalRoot,
  editHistoricalRoot,
  editStandardRoot,
  showStandardRootHistory,
  saveHistoricalRootEdit,
  saveStandardRootEdit,
  removeStandardRoot,
  clearHistoricalRoots,
  copySQL,
  generateDDL,
  selectedConfig,
  savedConfigs,
  operatorName,
  testing,
  apiKeySaved,
  saveDialogVisible,
  saveForm,
  loadConfigs,
  loadProjectConfig,
  resetApiKey,
  showSaveAsDialog,
  saveCurrentLlmConfig,
  saveLlmConfigAs,
  saveProjectConfig,
  setAsDefault,
  deleteConfig,
  testConnection,
  batchGenerating,
  batchProgress,
  batchProgressPercent,
  batchResult,
  batchNewRoots,
  currentTaskId,
  realProgress,
  fieldStats,
  fieldProgress,
  cancelBatchTask,
  resetGenerationTaskState,
  startFallbackProgress,
  startProgressPolling,
  dbConnections,
  testingDbConnectionId,
  dbConnectionDialogVisible,
  dbConnectionForm,
  loadDbConnections,
  showDbConnectionDialog,
  saveDbConnection,
  testDbConnection,
  deleteDbConnection,
} = useWorkspaceApp()
</script>

