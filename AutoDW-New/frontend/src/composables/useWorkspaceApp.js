import { ref, reactive, watch, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index.mjs'
import { ElMessageBox } from 'element-plus/es/components/message-box/index.mjs'
import * as XLSX from 'xlsx'
import {
  downloadTemplate as downloadTemplateApi,
  downloadBatchTemplate as downloadBatchTemplateApi,
  parseFile,
  saveNewRoots as saveNewRootsApi,
  generateSingleDdl,
} from '../api/workspace'
import {
  getStandards,
  createStandard,
  updateStandard,
  deleteStandard as deleteStandardApi,
  setStandardActive,
} from '../api/standards'
import {
  getWordRoots,
  saveWordRoots as saveWordRootsApi,
  getStandardRoots,
  updateStandardRoot as updateStandardRootApi,
  deleteStandardRoot as deleteStandardRootApi,
  getHistoricalRoots,
  saveHistoricalRoots as saveHistoricalRootsApi,
  clearHistoricalRoots as clearHistoricalRootsApi,
  getGovernanceProgress,
  runGovernance as runGovernanceApi,
  applyGovernance as applyGovernanceApi,
} from '../api/rootCatalog'
import { getDdlHistory, executeDdlHistory, downloadDdlHistory, deleteDdlHistory } from '../api/ddlHistory'
import {
  getPromptSegments,
  resetPromptSegment as resetPromptSegmentApi,
  resetPromptSegments as resetPromptSegmentsApi,
  savePromptSegment as savePromptSegmentApi,
  savePromptSegments as savePromptSegmentsApi,
} from '../api/promptSegments'
import { startBatchGeneration, startTextGeneration } from '../api/generationTasks'
import { useGenerationTask } from './useGenerationTask'
import { useDbConnections } from './useDbConnections'
import { useLlmConfig } from './useLlmConfig'
import { formatRootSnapshot, mergeRootLists, normalizeRootItem } from './rootCatalogUtils'

export function useWorkspaceApp() {
  const encodeKey = (str) => btoa(encodeURIComponent(str))
  const decodeKey = (str) => {
    try {
      return decodeURIComponent(atob(str))
    } catch {
      return ''
    }
  }

  const DEFAULT_PROMPT = `你是一位专业的数据仓库DDL生成专家。请严格遵守当前词根模式，不要把全称和缩写混用。

  【当前词根模式强制约束】
  {root_constraints}
  {root_reuse_principle}

  【基础词根约定】
  【地址、位置、住址】→ 必须是 address
  【创建、新增、新建时间】→ 必须是 create + time
  【修改、更新、编辑时间】→ 必须是 update + time
  【描述、说明、备注】→ 必须是 desc 或 description
  【版本、版次】→ 必须是 version
  【路径、文件路径】→ 必须是 path
  【用户、操作人员】→ 必须是 user
  【密码、密钥】→ 必须是 password
  【邮箱、电子邮箱】→ 必须是 email
  【电话、手机号】→ 必须是 phone
  【价格、单价】→ 必须是 price
  【开始、起始日期】→ 必须是 start + date
  【结束、截止日期】→ 必须是 end + date
  【备注、注释】→ 必须是 remark
  【链接、网址】→ 必须是 url
  【大小、文件大小】→ 必须是 size
  【创建人、创建者】→ 必须是 creator
  【修改人、更新人】→ 必须是 updater
  【分类、类别分组】→ 必须是 category
  【标签、标记】→ 必须是 tag
  【费用、金额、成本、花费】→ 必须是amount或amt

  要求：
  1. 字段名和表名主体必须符合【当前词根模式强制约束】。
  2. 只输出 CREATE TABLE 和 COMMENT 语句，不要解释。
  3. 如发现新词根，在 SQL 结束后按【新词根】词根全称:词根缩写:中文名称:推荐字段类型 输出。
  `

  const activeMenu = ref('config')
  const ABBR_MAX_LEN_MIN = 4
  const ABBR_MAX_LEN_MAX = 10
  const normalizeAbbrMaxLen = (value) => {
    const parsed = Number(value)
    if (!Number.isFinite(parsed)) return ABBR_MAX_LEN_MIN
    return Math.max(ABBR_MAX_LEN_MIN, Math.min(ABBR_MAX_LEN_MAX, Math.round(parsed)))
  }
  const llmConfig = reactive({
    apiKey: '',
    apiUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    model: 'qwen3.5-122b-a10b',
    temperature: 0.3,
    abbrMaxLen: 4,
    industryContext: '',
  })
  const {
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
  } = useLlmConfig({ llmConfig, normalizeAbbrMaxLen, encodeKey, decodeKey })

  const wordRootsTab = ref('text')
  const wordRootsText = ref('')
  const wordRootsFileName = ref('')
  const parsedWordRoots = ref([])
  const wordRootsUpload = ref(null)
  const wordRootsFile = ref(null)

  const standardsTab = ref('text')
  const standardsText = ref('')

  const standardsViewTab = ref('edit')
  const standardsContent = ref('')
  const standardsList = ref([])
  const currentStandardId = ref('')
  const promptSegments = ref([])
  const activePromptSegments = ref([])
  const promptSegmentsLoading = ref(false)
  const promptSegmentsSaving = ref(false)
  const promptSegmentSavingMap = ref({})
  const promptSegmentResettingMap = ref({})
  const promptSegmentsMigrationNotice = ref('')
  const selectedPromptSegmentKey = ref('')
  const selectedPromptSegment = computed(() => {
    return (
      promptSegments.value.find((item) => item.key === selectedPromptSegmentKey.value) || promptSegments.value[0] || null
    )
  })

  const promptPreviewPlaceholderPattern = /（系统自动注入：([^）]+)）/g

  const buildPromptModeConstraintText = (priority, abbrMaxLen) => {
    const normalizedMaxLen = normalizeAbbrMaxLen(abbrMaxLen)
    const currentModeText = priority === 'abbr' ? '优先缩写' : '优先全称'
    return `模式约束优先：当前为“优先全称”时只能使用 full_root；当前为“优先缩写”时只能使用 abbr_root，且每个缩写词根最多 ${normalizedMaxLen} 个字母。当前配置：${currentModeText}。`
  }

  const buildPromptRootReuseText = (priority, abbrMaxLen) => {
    const normalizedMaxLen = normalizeAbbrMaxLen(abbrMaxLen)
    if (priority === 'abbr') {
      return `词根复用原则：同一个中文业务概念必须复用同一个 abbr_root，且每个缩写词根最多 ${normalizedMaxLen} 个字母。`
    }
    return '词根复用原则：同一个中文业务概念必须复用同一个 full_root，不允许混入 abbr_root。'
  }

  const buildPromptRootModeBlock = (priority, abbrMaxLen) => {
    const normalizedMaxLen = normalizeAbbrMaxLen(abbrMaxLen)
    if (priority === 'abbr') {
      return [
        '【词根模式修正要求】',
        `1. 当前为缩写模式，只能修正为词根库中的 abbr_root 或新的 <=${normalizedMaxLen} 字母缩写词根`,
        `2. 字段名和表名主体中的每个词根都不能超过 ${normalizedMaxLen} 个字母`,
        `3. 不允许输出 full_root、完整英文单词或超过 ${normalizedMaxLen} 个字母的词根`,
      ].join('\n')
    }
    return [
      '【词根模式修正要求】',
      '1. 当前为全称模式，只能修正为词根库中的 full_root 或新的完整英文词根',
      '2. 如果名称中出现词根库定义过的 abbr_root，必须替换为对应 full_root',
      '3. 不允许继续输出缩写、首字母缩写或截断词根',
    ].join('\n')
  }

  const buildPreviewTableValidationRules = () => {
    return [
      '1. 表名必须以 ods_/dim_/dwd_/dws_/ads_/input_ 之一开头。',
      '2. 表名必须包含合法的业务域结构，不能缺少主题域或主体名。',
      '3. 去掉分层前缀和主题域后，表名主体的每个词根都必须满足当前词根模式强制约束。',
      '4. 表名主体不得保留违反当前模式的旧词根、完整英文单词或非法缩写。',
    ].join('\n')
  }

  const buildPreviewFieldValidationRules = () => {
    return [
      '1. 同一张表内字段名必须唯一，禁止重复。',
      '2. 字段名不得使用 table、field、column 等保留字或无意义占位名。',
      '3. 字段中的每个词根必须来自当前模式下可用词根；若不存在则必须按当前模式生成新词根。',
      '4. 字段名必须继续满足当前词根模式强制约束，不能混用 full_root 和 abbr_root。',
      '5. 金额、数量等字段应尽量匹配对应基础词根后缀。',
      '6. 字段词根数量不得超过 4 个，总长度不得超过 60 个字符。',
      '7. 字段名不得包含 _attr、biz_attr、fld_、tbl_ 等禁用占位符。',
      '8. 字段中文含义若已在词根库中存在稳定映射，应优先沿用对应词根。',
    ].join('\n')
  }

  const resolvePromptPreviewRuntimeConfig = (segment = null) => {
    const stage = String(segment?.stage || '')
    const isTaskStage =
      stage === 'text-generate-ddl-task' || stage.startsWith('field_processor.') || stage.startsWith('unified_validator.')
    return {
      rootPriority: isTaskStage ? batchRootPriority.value : rootMatchPriority.value,
      databaseType: isTaskStage ? batchDbType.value : dbType.value,
      identifierCase: identifierCase.value,
    }
  }

  const normalizeIdentifierCase = (value) => (String(value || '').toLowerCase() === 'lower' ? 'lower' : 'upper')

  const applyIdentifierCase = (value, caseMode = identifierCase.value) => {
    return normalizeIdentifierCase(caseMode) === 'lower'
      ? String(value || '').toLowerCase()
      : String(value || '').toUpperCase()
  }

  const buildIdentifierCaseRule = (caseMode = identifierCase.value) => {
    const isLower = normalizeIdentifierCase(caseMode) === 'lower'
    const label = isLower ? '全部小写' : '全部大写'
    const example = isLower ? 'dwd.order_info / order_id' : 'DWD.ORDER_INFO / ORDER_ID'
    return `最终 DDL 的表名、schema 名、字段名和 COMMENT ON 引用中的英文标识符必须${label}，不得混用大小写；示例：${example}。`
  }

  const buildPreviewSystemPromptText = () => {
    const normalizedStandards = String(standardsContent.value || '').trim()
    if (!normalizedStandards) {
      return '你是一位数据仓库专家，请根据用户的建表需求生成符合规范的DDL语句，不要有思考和任何解释过程。'
    }
    return `你是一位数据仓库专家，必须严格遵循以下开发规范：\n\n${normalizedStandards}\n\n请根据用户的建表需求，使用规范中的词根和命名规则生成正确的DDL语句，不要有思考和任何解释过程。`
  }

  const buildPreviewTableFormat = (dbTypeValue, themePrefix = 'biz') => {
    const prefix = themePrefix || 'biz'
    const normalizedDbType = String(dbTypeValue || '').toLowerCase()
    if (normalizedDbType === 'postgresql') return `使用 schema.table 格式，表名包含业务域前缀（如 dwd.${prefix}_order）`
    if (normalizedDbType === 'oracle')
      return `使用大写 SCHEMA.TABLE 格式，表名包含业务域前缀（如 DWD.${prefix.toUpperCase()}_ORDER）`
    if (normalizedDbType === 'dm')
      return `使用 SCHEMA.TABLE 格式，表名包含业务域前缀，兼容达梦数据库（如 ${applyIdentifierCase(`dwd.${prefix}_order`)}）`
    return `使用下划线前缀表示分层与业务域（如 dwd_${prefix}_order）`
  }

  const buildPreviewTableNameExample = (dbTypeValue, themePrefix = 'biz') => {
    const prefix = themePrefix || 'biz'
    const normalizedDbType = String(dbTypeValue || '').toLowerCase()
    if (normalizedDbType === 'postgresql') return `dwd.${prefix}_order`
    if (normalizedDbType === 'oracle') return `DWD.${prefix.toUpperCase()}_ORDER`
    if (normalizedDbType === 'dm') return applyIdentifierCase(`dwd.${prefix}_order`)
    return `dwd_${prefix}_order`
  }

  const buildPreviewRootLines = (priority, limit = 40) => {
    const normalizedPriority = priority === 'abbr' ? 'abbr' : 'full'
    const maxLen = normalizeAbbrMaxLen(llmConfig.abbrMaxLen)
    const rows = standardRoots.value
      .map((root) => {
        const normalized = normalizeRootItem(root)
        const selectedRoot = normalizedPriority === 'abbr' ? normalized.abbr_root : normalized.full_root
        if (!normalized.chinese_name || !selectedRoot) return ''
        if (normalizedPriority === 'abbr' && selectedRoot.length > maxLen) return ''
        return `${normalized.chinese_name}:${selectedRoot}`
      })
      .filter(Boolean)
    if (!rows.length) return '当前标准词根库为空，运行时将按未命中中文词根触发模型翻译。'
    const suffix = rows.length > limit ? `\n... 共 ${rows.length} 条，预览仅展示前 ${limit} 条` : ''
    return rows.slice(0, limit).join('\n') + suffix
  }

  const buildPreviewRootList = (priority, limit = 80) => {
    const rootText = buildPreviewRootLines(priority, limit)
    if (rootText.startsWith('当前标准词根库为空')) return rootText
    return (
      rootText
        .split('\n')
        .filter((line) => line && !line.startsWith('...'))
        .map((line) => line.split(':').slice(1).join(':'))
        .join(', ') || '当前模式下没有可用词根。'
    )
  }

  const buildPreviewRootsToProcessText = (purpose) => {
    const tableCount = parsedBatchTables.value.length
    const fieldCount = parsedBatchTables.value.reduce((sum, table) => sum + Number(table.fieldCount || 0), 0)
    if (tableCount > 0) {
      return `运行时由当前 Excel 中未命中词根计算；当前已解析 ${tableCount} 张表、${fieldCount} 个字段。`
    }
    if (description.value?.trim()) {
      return `运行时由当前文本需求抽取字段后计算${purpose ? `（${purpose}）` : ''}；当前需求原文见“建表需求原文”。`
    }
    return `运行时根据本次任务未命中的中文词根自动注入${purpose ? `（${purpose}）` : ''}。`
  }

  const buildPromptPreviewContext = (segment = null) => {
    const normalizedIndustry = String(llmConfig.industryContext || '').trim()
    const industryBlock = normalizedIndustry
      ? `【行业背景】\n${normalizedIndustry}`
      : '【行业背景】\nxxx（运行时按当前行业背景参数注入）'
    const normalizedStandards = String(standardsContent.value || '').trim()
    const standardsBlock =
      normalizedStandards || (normalizedIndustry ? `行业背景：\n${normalizedIndustry}` : '未配置附加命名约束或行业背景')
    const runtimeConfig = resolvePromptPreviewRuntimeConfig(segment)
    const rootModeText = buildPromptModeConstraintText(runtimeConfig.rootPriority, llmConfig.abbrMaxLen)
    const rootReuseText = buildPromptRootReuseText(runtimeConfig.rootPriority, llmConfig.abbrMaxLen)
    const firstParsedTable = parsedBatchTables.value[0] || null
    const previewTableName = firstParsedTable?.tableName || '运行时按当前处理表注入'
    const previewThemePrefix = firstParsedTable?.subjectDomain || 'biz'

    return {
      行业背景: industryBlock,
      '附加命名约束/行业背景': standardsBlock,
      当前词根模式约束: rootModeText,
      词根模式强制约束: rootModeText,
      主题域缩写: '运行时根据表分层、显式主题域或命名推断结果自动注入',
      主题域缩写规则: normalizedStandards || '未配置主题域补充规则',
      数据库类型: runtimeConfig.databaseType,
      系统基础规则: buildPreviewSystemPromptText(),
      建表需求原文: description.value?.trim() || '运行时按当前输入内容注入',
      待翻译中文词根列表: buildPreviewRootsToProcessText('用于批量翻译'),
      待归一中文词根列表: buildPreviewRootsToProcessText('用于语义归一'),
      标准词根映射: buildPreviewRootLines(runtimeConfig.rootPriority),
      中文表名: previewTableName,
      表名格式要求: buildPreviewTableFormat(runtimeConfig.databaseType, previewThemePrefix),
      可用词根列表: buildPreviewRootList(runtimeConfig.rootPriority),
      词根复用原则: rootReuseText,
      当前词根模式说明: buildPromptRootModeBlock(runtimeConfig.rootPriority, llmConfig.abbrMaxLen),
      大小写要求: buildIdentifierCaseRule(runtimeConfig.identifierCase),
      已确定同义词归一表: '运行时由第 2 段“未匹配词根语义归一”的输出注入；若没有归一结果则为“无”。',
      输出示例: buildPreviewTableNameExample(runtimeConfig.databaseType, previewThemePrefix),
      问题表名: previewTableName,
      重复字段数量: '触发同表重复字段名修正时，由实际重复字段数量注入',
      重复英文字段名: '触发同表重复字段名修正时，由实际重复的英文字段名注入',
      待修正字段列表: '触发修正时按冲突字段注入，格式为：表名|字段序号|中文字段名:当前英文字段名:推荐字段类型',
      当前表内其他已使用字段名: '触发修正时按当前表已生成且未冲突的英文字段名注入',
      错误字段列表: '统一校验发现错误后注入，格式为：表名.字段序号.当前字段名:错误原因',
      表名校验规则: buildPreviewTableValidationRules(),
      字段校验规则: buildPreviewFieldValidationRules(),
    }
  }

  const buildPromptAutoContextSummary = (segment = null) => {
    const normalizedIndustry = String(llmConfig.industryContext || '').trim()
    const normalizedStandards = String(standardsContent.value || '').trim()
    const runtimeConfig = resolvePromptPreviewRuntimeConfig(segment)
    const modeText =
      runtimeConfig.rootPriority === 'abbr'
        ? `当前配置：优先缩写，缩写上限 ${normalizeAbbrMaxLen(llmConfig.abbrMaxLen)} 个字母`
        : '当前配置：优先全称'

    return {
      行业背景: normalizedIndustry ? '已配置，完整内容见 Prompt 预览' : '未配置',
      '附加命名约束/行业背景': normalizedStandards || normalizedIndustry ? '已配置，完整内容见 Prompt 预览' : '未配置',
      当前词根模式约束: modeText,
      词根模式强制约束: modeText,
      词根复用原则: modeText,
      主题域缩写: '运行时按表分层、显式主题域或命名推断注入',
      主题域缩写规则: normalizedStandards ? '已配置，完整内容见 Prompt 预览' : '未配置',
      数据库类型: runtimeConfig.databaseType,
      系统基础规则: '运行时自动注入',
      建表需求原文: description.value?.trim() ? '使用当前输入内容' : '运行时按输入内容注入',
      待翻译中文词根列表: '运行时按未命中词根注入',
      待归一中文词根列表: '运行时按未命中词根注入',
      标准词根映射: '运行时按标准词根库注入',
      中文表名: '运行时按当前处理表注入',
      表名格式要求: '运行时按数据库类型注入',
      可用词根列表: '运行时按标准词根筛选结果注入',
      大小写要求: buildIdentifierCaseRule(runtimeConfig.identifierCase),
      待修正字段列表: '运行时按冲突字段注入',
      错误字段列表: '运行时按校验结果注入',
      表名校验规则: '系统按统一校验器规则自动注入，完整内容见 Prompt 预览',
      字段校验规则: '系统按统一校验器规则自动注入，完整内容见 Prompt 预览',
    }
  }

  const renderPromptPreview = (template = '', segment = null) => {
    const contextMap = buildPromptPreviewContext(segment)
    return String(template || '').replace(promptPreviewPlaceholderPattern, (_match, label) => {
      return contextMap[label] || `运行时自动注入：${label}`
    })
  }

  const renderedSelectedPromptSystemPreview = computed(() => {
    return renderPromptPreview(selectedPromptSegment.value?.preview_system_prompt || '', selectedPromptSegment.value)
  })

  const renderedSelectedPromptUserPreview = computed(() => {
    return renderPromptPreview(selectedPromptSegment.value?.preview_user_prompt || '', selectedPromptSegment.value)
  })

  const selectedPromptAutoContextDetails = computed(() => {
    const segment = selectedPromptSegment.value
    if (!segment?.auto_context_labels?.length) return []
    const contextMap = buildPromptAutoContextSummary(segment)
    return segment.auto_context_labels.map((label) => ({
      label,
      value: contextMap[label] || `运行时自动注入：${label}`,
    }))
  })

  const formatPromptSegmentTitle = (title = '') => {
    return String(title || '').replace(/^\s*\d+\s*[.、]\s*/, '')
  }

  const batchFile = ref(null)
  const batchFileName = ref('')
  const generationMode = ref('text')
  const batchDbType = ref('mysql')
  const batchRootPriority = ref('abbr')
  const batchCutMode = ref('accurate')
  const batchEnableValidation = ref(true)
  const batchMaxWorkers = ref(5)
  const identifierCase = ref('upper')
  const identifierCaseOptions = [
    { label: '全部大写', value: 'upper' },
    { label: '全部小写', value: 'lower' },
  ]
  const parsedBatchTables = ref([])
  const showViolations = ref(false)
  const fieldStatsAvailable = computed(() => {
    return fieldStats.value !== null
  })
  const fieldProgressAvailable = computed(() => {
    return fieldProgress.value !== null
  })
  const fieldProgressPercent = computed(() => {
    if (!fieldProgress.value || !fieldProgress.value.total_items) return 0
    return Math.min(100, Math.round(((fieldProgress.value.completed_items || 0) / fieldProgress.value.total_items) * 100))
  })
  const defaultGenerationMilestoneTitles = computed(() => [
    generationMode.value === 'text' ? '输入解析' : '解析Excel',
    '字段分组',
    'jieba分词',
    '历史词根匹配',
    '生成字段名',
    '组装DDL',
    batchEnableValidation.value ? '最终校验' : '完成建表',
  ])

  const buildCompletedGenerationMilestones = () => {
    const sourceTitle = realProgress.value?.source_label || (generationMode.value === 'text' ? '输入解析' : '解析Excel')
    return [
      { step: 1, title: sourceTitle, status: 'completed', sub_progress: '' },
      { step: 2, title: '字段分组', status: 'completed', sub_progress: '' },
      { step: 3, title: 'jieba分词', status: 'completed', sub_progress: '' },
      { step: 4, title: '标准词根匹配', status: 'completed', sub_progress: '' },
      { step: 5, title: '生成字段名', status: 'completed', sub_progress: '' },
      { step: 6, title: '组装DDL', status: 'completed', sub_progress: '' },
      {
        step: 7,
        title: '最终校验',
        status: batchEnableValidation.value ? 'completed' : 'pending',
        optional: !batchEnableValidation.value,
        sub_progress: '',
      },
      { step: 8, title: '完成建表', status: 'completed', sub_progress: '' },
    ].filter((item) => !item.optional || item.status !== 'pending')
  }

  const {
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
  } = useGenerationTask({
    generationMode,
    parsedBatchTables,
    buildCompletedMilestones: buildCompletedGenerationMilestones,
    notify: ElMessage,
  })

  const generationMilestones = computed(() => {
    if (batchResult.value) {
      return buildCompletedGenerationMilestones()
    }

    const backendMilestones = realProgress.value?.milestones
    if (Array.isArray(backendMilestones) && backendMilestones.length > 0) {
      return backendMilestones
        .filter((item) => !item.optional || item.status !== 'pending')
        .map((item, index) => ({
          step: item.step || index + 1,
          title: item.title || defaultGenerationMilestoneTitles.value[index] || `步骤${index + 1}`,
          status: item.status || 'pending',
          sub_progress: item.sub_progress || '',
        }))
    }

    const total = defaultGenerationMilestoneTitles.value.length
    const activeStep = batchResult.value
      ? total
      : Math.max(1, Math.min(total, Math.ceil(((batchProgressPercent.value || 0) / 100) * total)))

    return defaultGenerationMilestoneTitles.value.map((title, index) => {
      const step = index + 1
      const status = step < activeStep || batchResult.value ? 'completed' : step === activeStep ? 'active' : 'pending'
      return { step, title, status, sub_progress: '' }
    })
  })
  let governanceProgressInterval = null
  let governanceServerProgressInterval = null

  const historyList = ref([])
  const historyLoading = ref(false)
  const historyViewDialog = ref(false)
  const currentHistoryDDL = ref('')
  const currentHistoryTitle = ref('')
  const currentHistoryRecord = ref(null)

  const rootMatchPriority = ref('abbr')
  const dbType = ref('mysql')
  const enableValidation = ref(true)
  const description = ref('')
  const generatedSQL = ref('')
  const generating = ref(false)
  const generateStartTime = ref(0)
  const generateDuration = ref(0)
  const currentDuration = ref(0)
  let timerInterval = null

  const singleNewRoots = ref([])

  const standardRoots = ref([])
  const historicalRoots = ref([])
  const governanceCandidates = ref([])
  const governanceRunning = ref(false)
  const governanceTaskId = ref('')
  const governanceActiveStep = ref(0)
  const governanceStatusText = ref('')
  const governanceDetailText = ref('')
  const governanceStartedAt = ref(0)
  const governanceElapsedMs = ref(0)
  const governanceStats = reactive({
    rawCount: 0,
    preparedCount: 0,
    filteredCount: 0,
    excludedStandardCount: 0,
    standardRootCount: 0,
    candidateCount: 0,
    promptLength: 0,
    llmElapsedMs: 0,
    chunkCount: 0,
    requestedWorkers: 0,
    actualWorkers: 0,
    completedChunks: 0,
    currentChunk: 0,
    activeChunksText: '',
  })
  const rootSearchQuery = ref('')
  const standardRootSearchQuery = ref('')
  const batchNewRootSearchQuery = ref('')
  const editRootDialogVisible = ref(false)
  const editHistoricalRootIndex = ref(-1)
  const standardRootEditDialogVisible = ref(false)
  const standardRootHistoryDialogVisible = ref(false)
  const editingStandardRootId = ref('')
  const currentStandardRootTitle = ref('')
  const currentStandardRootHistory = ref([])
  const editingRoot = reactive({
    business_domain: '',
    domain_code: '',
    chinese_name: '',
    full_root: '',
    abbr_root: '',
    recommended_type: '',
  })
  const editingStandardRoot = reactive({
    root_id: '',
    business_domain: '',
    domain_code: '',
    chinese_name: '',
    full_root: '',
    abbr_root: '',
    recommended_type: '',
    updated_at: '',
    change_history: [],
  })
  const governanceProgressVisible = computed(
    () => governanceRunning.value || governanceStatusText.value || governanceCandidates.value.length > 0,
  )
  const governanceProgressPercent = computed(() => Math.round(((governanceActiveStep.value + 1) / 7) * 100))
  const governanceElapsedText = computed(() => formatDuration(governanceElapsedMs.value))
  const governanceMilestoneTitles = [
    '加载历史词根',
    '清洗去重',
    '构建治理提示词',
    '发送模型请求',
    '等待模型响应',
    '解析返回结果',
    '生成候选词根',
  ]

  const filteredHistoricalRoots = computed(() => {
    if (!rootSearchQuery.value) return historicalRoots.value
    const query = rootSearchQuery.value.toLowerCase()
    return historicalRoots.value.filter(
      (r) =>
        r.chinese_name?.toLowerCase().includes(query) ||
        r.full_root?.toLowerCase().includes(query) ||
        r.abbr_root?.toLowerCase().includes(query),
    )
  })

  const filteredStandardRoots = computed(() => {
    if (!standardRootSearchQuery.value) return standardRoots.value
    const query = standardRootSearchQuery.value.toLowerCase()
    return standardRoots.value.filter(
      (r) =>
        r.chinese_name?.toLowerCase().includes(query) ||
        r.full_root?.toLowerCase().includes(query) ||
        r.abbr_root?.toLowerCase().includes(query),
    )
  })

  const filteredBatchNewRoots = computed(() => {
    if (!batchNewRootSearchQuery.value) return batchNewRoots.value
    const query = batchNewRootSearchQuery.value.toLowerCase()
    return batchNewRoots.value.filter(
      (r) =>
        r.chinese_name?.toLowerCase().includes(query) ||
        r.full_root?.toLowerCase().includes(query) ||
        r.abbr_root?.toLowerCase().includes(query),
    )
  })

  const {
    dbConnections,
    testingDbConnectionId,
    dbConnectionDialogVisible,
    dbConnectionForm,
    loadDbConnections,
    showDbConnectionDialog,
    saveDbConnection,
    testDbConnection,
    deleteDbConnection,
  } = useDbConnections()

  const executeDialogVisible = ref(false)
  const executeRecord = ref(null)
  const selectedExecuteConnectionId = ref('')
  const executingHistoryDDL = ref(false)
  const matchedExecuteConnections = computed(() => {
    if (!executeRecord.value) return []
    return dbConnections.value.filter((conn) => conn.db_type === executeRecord.value.db_type)
  })
  const executeStatementCount = computed(() => {
    const ddl = executeRecord.value?.ddl || ''
    return (ddl.match(/\bCREATE\s+TABLE\b/gi) || []).length
  })

  const addRootDialogVisible = ref(false)
  const addRootTarget = ref('historical')
  const addRootForm = reactive({
    businessDomain: '',
    domainCode: '',
    chineseName: '',
    fullRoot: '',
    abbrRoot: '',
    recommendedType: '',
  })

  const formatDuration = (ms) => {
    if (ms < 1000) {
      return `${ms}ms`
    } else if (ms < 60000) {
      return `${(ms / 1000).toFixed(2)}秒`
    } else {
      const minutes = Math.floor(ms / 60000)
      const seconds = ((ms % 60000) / 1000).toFixed(2)
      return `${minutes}分${seconds}秒`
    }
  }

  const highlightSQL = (sql) => {
    if (!sql) return ''

    const keywords = [
      'CREATE',
      'TABLE',
      'IF',
      'NOT',
      'EXISTS',
      'DROP',
      'ALTER',
      'ADD',
      'MODIFY',
      'COLUMN',
      'PRIMARY',
      'KEY',
      'FOREIGN',
      'REFERENCES',
      'INDEX',
      'UNIQUE',
      'DEFAULT',
      'NULL',
      'NOT NULL',
      'AUTO_INCREMENT',
      'COMMENT',
      'ENGINE',
      'CHARSET',
      'COLLATE',
      'DEFAULT',
      'CHAR',
      'VARCHAR',
      'INT',
      'BIGINT',
      'SMALLINT',
      'TINYINT',
      'DECIMAL',
      'FLOAT',
      'DOUBLE',
      'DATE',
      'DATETIME',
      'TIMESTAMP',
      'TEXT',
      'LONGTEXT',
      'MEDIUMTEXT',
      'ENUM',
      'SET',
      'BOOL',
      'BOOLEAN',
      'ON',
      'CASCADE',
      'RESTRICT',
      'NO ACTION',
      'CONSTRAINT',
      'CHECK',
      'ORDER',
      'BY',
      'ASC',
      'DESC',
      'ENGINE=InnoDB',
      'CHARSET=utf8mb4',
    ]

    let result = sql.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

    keywords.forEach((keyword) => {
      const regex = new RegExp(`\\b(${keyword})\\b`, 'gi')
      result = result.replace(regex, '<span class="sql-keyword">$1</span>')
    })

    result = result.replace(/'([^']*)'/g, '<span class="sql-string">\'$1\'</span>')
    result = result.replace(/`([^`]*)`/g, '<span class="sql-backtick">`$1`</span>')
    result = result.replace(/--.*$/gm, '<span class="sql-comment">--$&</span>')
    result = result.replace(/\/\*[\s\S]*?\*\//g, '<span class="sql-comment">$&</span>')
    result = result.replace(/(\d+\.?\d*)/g, '<span class="sql-number">$1</span>')

    return result
  }

  const formatHistoryRoots = () => {
    if (historicalRoots.value.length === 0) return ''
    return historicalRoots.value
      .map((r) => {
        const parts = [
          r.business_domain || '',
          r.domain_code || '',
          r.chinese_name || '',
          r.full_root || '',
          r.abbr_root || '',
          r.recommended_type || '',
        ]
        return parts.join(':')
      })
      .join('\n')
  }

  const estimatePreparedHistoricalRoots = (roots = []) => {
    const seen = new Set()
    let count = 0
    roots.forEach((root) => {
      const normalized = normalizeRootItem(root)
      if (!normalized.chinese_name) return
      const key = [
        normalized.business_domain.toLowerCase(),
        normalized.domain_code.toLowerCase(),
        normalized.chinese_name.toLowerCase(),
        normalized.full_root.toLowerCase(),
        normalized.abbr_root.toLowerCase(),
        normalized.recommended_type.toLowerCase(),
      ].join('|')
      if (seen.has(key)) return
      seen.add(key)
      count += 1
    })
    return count
  }

  const buildStandardRootIndexes = (roots = []) => {
    const chinese = new Set()
    const full = new Set()
    const abbr = new Set()
    const pair = new Set()
    roots.forEach((root) => {
      const normalized = normalizeRootItem(root)
      const chineseName = normalized.chinese_name.toLowerCase()
      const fullRoot = normalized.full_root.toLowerCase()
      const abbrRoot = normalized.abbr_root.toLowerCase()
      if (chineseName) chinese.add(chineseName)
      if (fullRoot) full.add(fullRoot)
      if (abbrRoot) abbr.add(abbrRoot)
      if (fullRoot || abbrRoot) pair.add(`${fullRoot}|${abbrRoot}`)
    })
    return { chinese, full, abbr, pair }
  }

  const estimateGovernanceFilterStats = (historicalRoots = [], standardRootsList = []) => {
    const indexes = buildStandardRootIndexes(standardRootsList)
    const preparedMap = new Map()
    historicalRoots.forEach((root) => {
      const normalized = normalizeRootItem(root)
      if (!normalized.chinese_name) return
      const key = [
        normalized.business_domain.toLowerCase(),
        normalized.domain_code.toLowerCase(),
        normalized.chinese_name.toLowerCase(),
        normalized.full_root.toLowerCase(),
        normalized.abbr_root.toLowerCase(),
        normalized.recommended_type.toLowerCase(),
      ].join('|')
      if (!preparedMap.has(key)) {
        preparedMap.set(key, normalized)
      }
    })

    let excluded = 0
    let kept = 0
    preparedMap.forEach((root) => {
      const chineseName = root.chinese_name.toLowerCase()
      const fullRoot = root.full_root.toLowerCase()
      const abbrRoot = root.abbr_root.toLowerCase()
      const matchedStandard =
        (chineseName && indexes.chinese.has(chineseName)) ||
        (fullRoot && indexes.full.has(fullRoot)) ||
        (abbrRoot && indexes.abbr.has(abbrRoot)) ||
        ((fullRoot || abbrRoot) && indexes.pair.has(`${fullRoot}|${abbrRoot}`))
      if (matchedStandard) {
        excluded += 1
      } else {
        kept += 1
      }
    })

    return {
      preparedCount: preparedMap.size,
      excludedStandardCount: excluded,
      filteredCount: kept,
      standardRootCount: standardRootsList.length,
    }
  }

  const stopGovernanceHeartbeat = () => {
    if (governanceProgressInterval) {
      clearInterval(governanceProgressInterval)
      governanceProgressInterval = null
    }
    if (governanceServerProgressInterval) {
      clearInterval(governanceServerProgressInterval)
      governanceServerProgressInterval = null
    }
  }

  const startGovernanceHeartbeat = () => {
    stopGovernanceHeartbeat()
    governanceProgressInterval = setInterval(() => {
      governanceElapsedMs.value = Date.now() - governanceStartedAt.value
      if (governanceActiveStep.value === 4) {
        const dots = '.'.repeat((Math.floor(governanceElapsedMs.value / 1000) % 3) + 1)
        const chunkInfo =
          governanceStats.chunkCount > 0
            ? `，共 ${governanceStats.chunkCount} 批，已完成 ${governanceStats.completedChunks} 批`
            : ''
        governanceDetailText.value = `模型正在归并历史词根并补齐标准字段${dots}${chunkInfo}，已等待 ${formatDuration(governanceElapsedMs.value)}`
      }
    }, 1000)
  }

  const applyGovernanceProgress = (progress) => {
    if (!progress) return
    governanceStats.rawCount = progress.raw_root_count ?? governanceStats.rawCount
    governanceStats.preparedCount = progress.prepared_root_count ?? governanceStats.preparedCount
    governanceStats.filteredCount = progress.filtered_root_count ?? governanceStats.filteredCount
    governanceStats.excludedStandardCount = progress.excluded_standard_count ?? governanceStats.excludedStandardCount
    governanceStats.standardRootCount = progress.standard_root_count ?? governanceStats.standardRootCount
    governanceStats.chunkCount = progress.chunk_count ?? governanceStats.chunkCount
    governanceStats.requestedWorkers = progress.requested_workers ?? governanceStats.requestedWorkers
    governanceStats.actualWorkers = progress.actual_workers ?? governanceStats.actualWorkers
    governanceStats.completedChunks = progress.completed_chunks ?? governanceStats.completedChunks
    governanceStats.currentChunk = progress.current_chunk ?? governanceStats.currentChunk
    governanceStats.candidateCount = progress.final_candidate_count ?? governanceStats.candidateCount
    governanceStats.llmElapsedMs = progress.llm_elapsed_ms ?? governanceStats.llmElapsedMs
    governanceStats.activeChunksText =
      Array.isArray(progress.active_chunks) && progress.active_chunks.length > 0 ? progress.active_chunks.join(', ') : ''

    if (progress.stage === 'chunk_running') {
      governanceActiveStep.value = 4
      governanceStatusText.value = `第 5/7 步：分批治理中`
    } else if (progress.stage === 'merge_running') {
      governanceActiveStep.value = 4
      governanceStatusText.value = `第 5/7 步：全局合并中`
    } else if (progress.stage === 'filtering_standard') {
      governanceActiveStep.value = 1
      governanceStatusText.value = '第 2/7 步：清洗并过滤标准词根'
    } else if (progress.stage === 'completed') {
      governanceActiveStep.value = 6
      governanceStatusText.value = progress.message || governanceStatusText.value
    } else if (progress.stage && governanceRunning.value) {
      governanceStatusText.value = progress.message || governanceStatusText.value
    }

    if (progress.message && governanceRunning.value) {
      governanceDetailText.value = progress.message
    }
  }

  const startGovernanceProgressPolling = (taskId) => {
    if (!taskId) return
    governanceTaskId.value = taskId
    if (governanceServerProgressInterval) {
      clearInterval(governanceServerProgressInterval)
    }
    const poll = async () => {
      try {
        const response = await getGovernanceProgress(taskId)
        if (response.data.code === 0 && response.data.data) {
          applyGovernanceProgress(response.data.data)
        }
      } catch (error) {
        console.error('加载治理进度失败:', error)
      }
    }
    poll()
    governanceServerProgressInterval = setInterval(poll, 1000)
  }

  const parseWordRootsTextInput = () => {
    return wordRootsText.value
      .split('\n')
      .map((line) => line.trim())
      .filter((line) => line && !line.startsWith('#') && !line.startsWith('//'))
      .map((line) =>
        line
          .replace(/：/g, ':')
          .split(':')
          .map((part) => part.trim()),
      )
      .map((parts) => {
        if (parts.length >= 6) {
          return normalizeRootItem({
            business_domain: parts[0],
            domain_code: parts[1],
            chinese_name: parts[2],
            full_root: parts[3],
            abbr_root: parts[4],
            recommended_type: parts[5],
          })
        }
        if (parts.length >= 4) {
          return normalizeRootItem({
            chinese_name: parts[0],
            full_root: parts[1],
            abbr_root: parts[2],
            recommended_type: parts[3],
          })
        }
        if (parts.length >= 2) {
          return normalizeRootItem({
            chinese_name: parts[0],
            full_root: parts[1],
            abbr_root: parts[2] || '',
            recommended_type: parts[3] || '',
          })
        }
        return null
      })
      .filter((item) => item && item.chinese_name)
  }

  const downloadTemplate = async () => {
    try {
      const response = await downloadTemplateApi()
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.download = '词根模板.xlsx'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      ElMessage.success('模板下载成功')
    } catch {
      ElMessage.error('模板下载失败')
    }
  }

  const handleWordRootsFileChange = (file) => {
    wordRootsFileName.value = file.name
    wordRootsFile.value = file.raw
  }

  const parseWordRootsFile = async () => {
    if (!wordRootsFile.value) return
    try {
      const formData = new FormData()
      formData.append('file', wordRootsFile.value)
      formData.append('parse_type', 'roots')
      const response = await parseFile(formData)
      if (response.data.code === 0) {
        parsedWordRoots.value = (response.data.data || []).map(normalizeRootItem).filter((item) => item.chinese_name)
        ElMessage.success(`成功解析 ${parsedWordRoots.value.length} 条词根`)
      }
    } catch {
      ElMessage.error('文件解析失败')
    }
  }

  const previewWordRootsInput = async () => {
    if (wordRootsTab.value === 'text') {
      parsedWordRoots.value = parseWordRootsTextInput()
      if (parsedWordRoots.value.length === 0) {
        ElMessage.warning('没有解析到有效词根，请至少填写中文名称')
        return
      }
      ElMessage.success(`成功解析 ${parsedWordRoots.value.length} 条词根`)
      return
    }

    await parseWordRootsFile()
  }

  const saveWordRoots = async () => {
    if (wordRootsTab.value === 'text') {
      parsedWordRoots.value = parseWordRootsTextInput()
    } else if (parsedWordRoots.value.length === 0) {
      await parseWordRootsFile()
    }

    if (parsedWordRoots.value.length === 0) {
      ElMessage.warning('没有可保存的词根')
      return
    }
    try {
      await saveWordRootsApi(parsedWordRoots.value)
      await loadGovernanceData()
      ElMessage.success('标准词根保存成功')
    } catch (error) {
      ElMessage.error('保存失败: ' + (error.message || '未知错误'))
    }
  }

  const saveStandardRoots = async (roots, successMessage = '标准词根保存成功') => {
    await saveWordRootsApi(roots)
    await loadGovernanceData()
    ElMessage.success(successMessage)
  }

  const clearWordRootsFile = () => {
    wordRootsFileName.value = ''
    wordRootsFile.value = null
    parsedWordRoots.value = []
    if (wordRootsUpload.value) {
      wordRootsUpload.value.clearFiles()
    }
  }

  const loadStandards = async () => {
    try {
      const response = await getStandards()
      if (response.data.code === 0) {
        const data = response.data.data
        if (data && Array.isArray(data)) {
          standardsList.value = data
          if (!currentStandardId.value && standardsList.value.length > 0) {
            selectStandard(standardsList.value[0])
          }
        } else {
          standardsList.value = []
        }
      }
    } catch (error) {
      console.error('加载规范失败:', error)
    }
  }

  const selectStandard = (row) => {
    currentStandardId.value = row.id
    standardsContent.value = row.content || ''
  }

  const createNewStandard = () => {
    currentStandardId.value = ''
    standardsContent.value = ''
    ElMessage.info('请在下方编辑区输入新的规范内容，保存时需要输入规范名称')
  }

  const editStandard = (row) => {
    currentStandardId.value = row.id
    standardsContent.value = row.content || ''
  }

  const deleteStandard = async (id) => {
    try {
      const response = await deleteStandardApi(id)
      if (response.data.code === 0) {
        ElMessage.success('删除成功')
        loadStandards()
        if (currentStandardId.value === id) {
          standardsContent.value = ''
          currentStandardId.value = ''
        }
      }
    } catch (error) {
      ElMessage.error('删除失败: ' + (error.message || '未知错误'))
    }
  }

  const toggleStandardActive = async (standard) => {
    try {
      const response = await setStandardActive(standard.id, !standard.is_active)
      if (response.data.code === 0) {
        const message = standard.is_active ? '已禁用规范' : '已启用规范'
        ElMessage.success(message)
        loadStandards()
      }
    } catch (error) {
      ElMessage.error('操作失败: ' + (error.message || '未知错误'))
    }
  }

  const saveStandards = async () => {
    if (!standardsContent.value.trim()) {
      ElMessage.warning('请输入规范内容')
      return
    }

    let standardName = ''
    if (currentStandardId.value) {
      const existingStandard = standardsList.value.find((s) => s.id === currentStandardId.value)
      if (existingStandard) {
        standardName = existingStandard.name
      }
    }

    if (!standardName) {
      try {
        const name = await ElMessageBox.prompt('请输入规范名称', '新建规范', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          inputPlaceholder: '例如：数仓命名规范',
        })
        standardName = name.value || '未命名规范'
      } catch {
        ElMessage.info('已取消保存')
        return
      }
    }

    try {
      let response
      if (currentStandardId.value) {
        response = await updateStandard(currentStandardId.value, {
          content: standardsContent.value,
          name: standardName,
        })
      } else {
        response = await createStandard({
          content: standardsContent.value,
          name: standardName,
        })
      }
      if (response.data.code === 0) {
        ElMessage.success('规范保存成功')
        loadStandards()
      }
    } catch (error) {
      ElMessage.error('保存失败: ' + (error.message || '未知错误'))
    }
  }

  const loadPromptSegments = async () => {
    promptSegmentsLoading.value = true
    try {
      const response = await getPromptSegments()
      if (response.data.code === 0 && Array.isArray(response.data.data)) {
        promptSegments.value = response.data.data
        promptSegmentsMigrationNotice.value = response.data.migration_notice || ''
        activePromptSegments.value = response.data.data.map((item) => item.key)
        if (!selectedPromptSegmentKey.value && response.data.data.length > 0) {
          selectedPromptSegmentKey.value = response.data.data[0].key
        }
      } else {
        ElMessage.error(response.data.message || '加载分段提示词失败')
      }
    } catch (error) {
      console.error('加载分段提示词失败:', error)
      ElMessage.error('加载分段提示词失败: ' + (error.message || '未知错误'))
    } finally {
      promptSegmentsLoading.value = false
    }
  }

  const savePromptSegments = async () => {
    promptSegmentsSaving.value = true
    try {
      const response = await savePromptSegmentsApi(
        promptSegments.value.map((item) => ({
          key: item.key,
          guidance: item.guidance || '',
        })),
      )
      if (response.data.code === 0) {
        promptSegments.value = response.data.data || promptSegments.value
        promptSegmentsMigrationNotice.value = response.data.migration_notice || ''
        ElMessage.success('分段提示词保存成功')
      } else {
        ElMessage.error(response.data.message || '保存分段提示词失败')
      }
    } catch (error) {
      ElMessage.error('保存分段提示词失败: ' + (error.message || '未知错误'))
    } finally {
      promptSegmentsSaving.value = false
    }
  }

  const savePromptSegment = async (segment) => {
    if (!segment?.key) return
    promptSegmentSavingMap.value = { ...promptSegmentSavingMap.value, [segment.key]: true }
    try {
      const response = await savePromptSegmentApi(segment.key, {
        guidance: segment.guidance || '',
      })
      if (response.data.code === 0) {
        promptSegments.value = response.data.data || promptSegments.value
        ElMessage.success(`${segment.title || '本段'}保存成功`)
      } else {
        ElMessage.error(response.data.message || '保存本段提示词失败')
      }
    } catch (error) {
      ElMessage.error('保存本段提示词失败: ' + (error.message || '未知错误'))
    } finally {
      promptSegmentSavingMap.value = { ...promptSegmentSavingMap.value, [segment.key]: false }
    }
  }

  const resetPromptSegments = async () => {
    promptSegmentsLoading.value = true
    try {
      const response = await resetPromptSegmentsApi()
      if (response.data.code === 0) {
        promptSegments.value = response.data.data || []
        promptSegmentsMigrationNotice.value = ''
        activePromptSegments.value = promptSegments.value.map((item) => item.key)
        selectedPromptSegmentKey.value = promptSegments.value[0]?.key || ''
        ElMessage.success('已恢复内置分段提示词')
      } else {
        ElMessage.error(response.data.message || '恢复内置分段提示词失败')
      }
    } catch (error) {
      ElMessage.error('恢复内置分段提示词失败: ' + (error.message || '未知错误'))
    } finally {
      promptSegmentsLoading.value = false
    }
  }

  const resetPromptSegment = async (segment) => {
    if (!segment?.key) return
    promptSegmentResettingMap.value = { ...promptSegmentResettingMap.value, [segment.key]: true }
    try {
      const response = await resetPromptSegmentApi(segment.key)
      if (response.data.code === 0) {
        promptSegments.value = response.data.data || promptSegments.value
        promptSegmentsMigrationNotice.value = ''
        ElMessage.success(`${segment.title || '本段'}已恢复内置`)
      } else {
        ElMessage.error(response.data.message || '恢复本段内置提示词失败')
      }
    } catch (error) {
      ElMessage.error('恢复本段内置提示词失败: ' + (error.message || '未知错误'))
    } finally {
      promptSegmentResettingMap.value = { ...promptSegmentResettingMap.value, [segment.key]: false }
    }
  }

  const selectPromptSegment = (segment) => {
    if (!segment?.key) return
    selectedPromptSegmentKey.value = segment.key
    activePromptSegments.value = [segment.key]
  }

  const handleBatchFileChange = (file) => {
    batchFileName.value = file.name
    batchFile.value = file.raw
    batchResult.value = null
    parsedBatchTables.value = []
    ElMessage.info('文件已选择，正在解析...')

    const reader = new FileReader()
    reader.onload = (e) => {
      try {
        const data = new Uint8Array(e.target.result)
        const workbook = XLSX.read(data, { type: 'array' })
        const sheetName = workbook.SheetNames[0]
        const worksheet = workbook.Sheets[sheetName]
        const jsonData = XLSX.utils.sheet_to_json(worksheet)

        console.log('解析到的数据:', jsonData)

        const tables = {}
        const subjectDomainMap = {}
        for (const row of jsonData) {
          const tableName = row['表名']
          const layer = row['表分层'] || ''
          const subjectDomain = row['主题域'] || ''
          const fieldName = row['字段名']
          const fieldType = row['推荐字段类型'] || 'VARCHAR(255)'

          if (!tableName || !fieldName) continue

          if (!tables[tableName]) {
            tables[tableName] = {
              tableName,
              layer,
              fields: [],
            }
            subjectDomainMap[tableName] = new Set()
          }
          if (subjectDomain) {
            subjectDomainMap[tableName].add(subjectDomain)
          }
          tables[tableName].fields.push({ name: fieldName, type: fieldType })
        }

        parsedBatchTables.value = Object.values(tables).map((t) => {
          const domains = subjectDomainMap[t.tableName] || new Set()
          const domainList = [...domains]
          let finalDomain = domainList.length > 0 ? domainList[0] : ''
          if (domainList.length > 1) {
            console.warn(`表[${t.tableName}]存在多个主题域值: ${domainList.join(', ')}，已取第一个`)
          }
          return {
            tableName: t.tableName,
            layer: t.layer,
            subjectDomain: finalDomain,
            fieldCount: t.fields.length,
            fields: t.fields.map((f) => `${f.name}(${f.type})`).join(', '),
          }
        })

        console.log('解析结果:', parsedBatchTables.value)
        ElMessage.success(`解析完成，共 ${parsedBatchTables.value.length} 张表`)
      } catch (error) {
        ElMessage.error('Excel解析失败: ' + error.message)
        console.error('Excel解析错误:', error)
      }
    }
    reader.readAsArrayBuffer(file.raw)
  }

  const downloadBatchTemplate = () => {
    downloadBatchTemplateApi()
      .then((response) => {
        const url = window.URL.createObjectURL(new Blob([response.data]))
        const link = document.createElement('a')
        link.href = url
        link.setAttribute('download', '批量建表模板.xlsx')
        document.body.appendChild(link)
        link.click()
        link.remove()
        ElMessage.success('模板下载成功')
      })
      .catch(() => {
        ElMessage.error('模板下载失败，请检查后端服务')
      })
  }

  const startTextGenerate = async () => {
    if (!description.value.trim()) {
      ElMessage.warning('请输入建表需求')
      return
    }
    if (!llmConfig.apiKey) {
      ElMessage.warning('请先在基础配置中设置API Key')
      return
    }

    resetGenerationTaskState()

    try {
      const response = await startTextGeneration({
        llm_config: {
          api_key: llmConfig.apiKey,
          api_url: llmConfig.apiUrl,
          model: llmConfig.model,
          temperature: llmConfig.temperature,
          abbr_max_len: llmConfig.abbrMaxLen,
          industry_context: llmConfig.industryContext || '',
        },
        description: description.value,
        db_type: batchDbType.value,
        root_match_priority: batchRootPriority.value,
        identifier_case: identifierCase.value,
        cut_mode: batchCutMode.value,
        enable_validation: batchEnableValidation.value,
        task_id: currentTaskId.value,
        operator_name: operatorName.value || '',
      })

      if (response.data.code === 0) {
        ElMessage.info('任务已启动，正在处理...')
        startProgressPolling()
      } else {
        ElMessage.error(response.data.message || '任务启动失败')
        batchGenerating.value = false
      }
    } catch (error) {
      ElMessage.error('任务启动失败: ' + (error.message || '未知错误'))
      console.error(error)
      batchGenerating.value = false
    }
  }

  const handleStandardRootsImportFileChange = async (file) => {
    if (!file?.raw) {
      return
    }
    try {
      const formData = new FormData()
      formData.append('file', file.raw)
      formData.append('parse_type', 'roots')
      const response = await parseFile(formData)
      const parsedRoots =
        response.data.code === 0
          ? (response.data.data || []).map(normalizeRootItem).filter((item) => item.chinese_name)
          : []
      if (parsedRoots.length === 0) {
        ElMessage.warning('没有解析到可导入的标准词根')
        return
      }
      const mergedRoots = mergeRootLists(standardRoots.value, parsedRoots)
      await saveStandardRoots(mergedRoots, `标准词根导入成功，共新增/合并 ${parsedRoots.length} 条`)
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || error.message || '标准词根导入失败')
    }
  }

  const exportStandardRootsToExcel = () => {
    if (standardRoots.value.length === 0) {
      ElMessage.warning('暂无可导出的标准词根')
      return
    }
    const exportRows = standardRoots.value.map((item) => {
      const normalized = normalizeRootItem(item)
      return {
        业务域: normalized.business_domain,
        域编码: normalized.domain_code,
        中文名称: normalized.chinese_name,
        全称词根: normalized.full_root,
        缩写词根: normalized.abbr_root,
        推荐类型: normalized.recommended_type,
      }
    })
    const worksheet = XLSX.utils.json_to_sheet(exportRows)
    const workbook = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(workbook, worksheet, '标准词根')
    XLSX.writeFile(workbook, '标准词根.xlsx')
    ElMessage.success('标准词根导出成功')
  }

  const startBatchGenerate = async () => {
    if (!batchFile.value) {
      ElMessage.warning('请先选择Excel文件')
      return
    }
    if (!llmConfig.apiKey) {
      ElMessage.warning('请先在基础配置中设置API Key')
      return
    }

    resetGenerationTaskState()

    const formData = new FormData()
    formData.append('file', batchFile.value)
    formData.append('api_key', llmConfig.apiKey)
    formData.append('api_url', llmConfig.apiUrl)
    formData.append('model', llmConfig.model)
    formData.append('industry_context', llmConfig.industryContext || '')
    formData.append('db_type', batchDbType.value)
    formData.append('root_match_priority', batchRootPriority.value)
    formData.append('identifier_case', identifierCase.value)
    formData.append('cut_mode', batchCutMode.value)
    formData.append('enable_validation', batchEnableValidation.value)
    formData.append('max_workers', batchMaxWorkers.value)
    formData.append('task_id', currentTaskId.value)
    formData.append('temperature', llmConfig.temperature)
    formData.append('abbr_max_len', llmConfig.abbrMaxLen)
    formData.append('operator_name', operatorName.value || '')

    try {
      const response = await startBatchGeneration(formData)

      if (response.data.code === 0) {
        ElMessage.info('任务已启动，正在处理...')
        startProgressPolling()
        startFallbackProgress()
      } else {
        ElMessage.error(response.data.message || '任务启动失败')
        batchGenerating.value = false
      }
    } catch (error) {
      ElMessage.error('任务启动失败: ' + (error.message || '未知错误'))
      console.error(error)
      batchGenerating.value = false
    }
  }

  const startGenerate = async () => {
    if (generationMode.value === 'text') {
      await startTextGenerate()
      return
    }
    await startBatchGenerate()
  }

  const copyBatchDDL = async () => {
    if (batchResult.value && batchResult.value.full_ddl) {
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(batchResult.value.full_ddl)
          ElMessage.success('SQL已复制到剪贴板')
        } else {
          const textArea = document.createElement('textarea')
          textArea.value = batchResult.value.full_ddl
          textArea.style.position = 'fixed'
          textArea.style.left = '-9999px'
          textArea.style.top = '-9999px'
          document.body.appendChild(textArea)
          textArea.focus()
          textArea.select()
          try {
            document.execCommand('copy')
            ElMessage.success('SQL已复制到剪贴板')
          } catch {
            ElMessage.error('复制失败，请手动复制')
          }
          document.body.removeChild(textArea)
        }
      } catch (error) {
        console.error('复制失败:', error)
        ElMessage.error('复制失败，请手动复制')
      }
    }
  }

  const downloadBatchDDL = () => {
    if (!batchResult.value || !batchResult.value.full_ddl) {
      ElMessage.warning('没有可下载的SQL')
      return
    }

    const blob = new Blob([batchResult.value.full_ddl], { type: 'text/plain;charset=utf-8' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `batch_ddl_${Date.now()}.sql`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    ElMessage.success('SQL文件下载成功')
  }

  const validateRootItem = (item) => {
    const requiredFields = ['chinese_name']
    const missingFields = requiredFields.filter((field) => !item[field])
    if (missingFields.length > 0) {
      console.warn('词根数据缺少必填字段:', { item, missingFields })
      return false
    }
    return true
  }

  const saveBatchNewRoots = async () => {
    if (batchNewRoots.value.length === 0) {
      ElMessage.warning('没有新词根需要保存')
      return
    }

    console.log('准备保存批量新词根，数据结构:', batchNewRoots.value)

    // 验证数据结构
    const validRoots = batchNewRoots.value.filter(validateRootItem)
    if (validRoots.length === 0) {
      ElMessage.error('没有有效的词根数据可保存，请检查数据格式')
      return
    }

    try {
      const response = await saveNewRootsApi(validRoots)
      if (response.data.code === 0) {
        ElMessage.success(response.data.message || '新词根保存成功')
        batchNewRoots.value = []
        await loadGovernanceData()
      } else {
        ElMessage.error(response.data.message || '保存失败')
      }
    } catch (error) {
      console.error('保存批量新词根失败:', error)
      if (error.response) {
        console.error('错误响应:', error.response.data)
      }
      ElMessage.error('保存新词根失败，请查看控制台了解详细信息')
    }
  }

  const saveSingleNewRoots = async () => {
    if (singleNewRoots.value.length === 0) {
      ElMessage.warning('没有新词根需要保存')
      return
    }

    console.log('准备保存单个新词根，数据结构:', singleNewRoots.value)

    // 验证数据结构
    const validRoots = singleNewRoots.value.filter(validateRootItem)
    if (validRoots.length === 0) {
      ElMessage.error('没有有效的词根数据可保存，请检查数据格式')
      return
    }

    try {
      const response = await saveNewRootsApi(validRoots)
      if (response.data.code === 0) {
        ElMessage.success(response.data.message || '新词根保存成功')
        singleNewRoots.value = []
        await loadGovernanceData()
      } else {
        ElMessage.error(response.data.message || '保存失败')
      }
    } catch (error) {
      console.error('保存单个新词根失败:', error)
      if (error.response) {
        console.error('错误响应:', error.response.data)
      }
      ElMessage.error('保存新词根失败，请查看控制台了解详细信息')
    }
  }

  const loadHistory = async () => {
    historyLoading.value = true
    try {
      const response = await getDdlHistory({ limit: 20 })
      if (response.data.code === 0) {
        historyList.value = response.data.data
      }
    } catch (error) {
      ElMessage.error('加载历史记录失败')
      console.error(error)
    } finally {
      historyLoading.value = false
    }
  }

  const formatTimestamp = (timestamp) => {
    if (!timestamp) return ''
    const date = new Date(timestamp)
    return date.toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    })
  }

  const formatDbType = (db_type) => {
    if (!db_type) return '-'
    const dbMap = {
      mysql: '🐬 MySQL',
      postgresql: '🐘 PostgreSQL',
      oracle: '🔶 Oracle',
      dm: '🔷 达梦',
    }
    return dbMap[db_type] || db_type
  }

  const formatRootPriority = (priority) => {
    if (!priority) return '-'
    return priority === 'full' ? '全称' : '缩写'
  }

  const formatHistoryDescription = (text) => {
    if (!text) return '-'
    return (
      String(text)
        .replace(/^\s*(批量建表|单独建表|单一建表)\s*[:：\-—]?\s*/u, '')
        .trim() || '-'
    )
  }

  const viewHistoryDDL = (record) => {
    currentHistoryDDL.value = record.ddl
    currentHistoryTitle.value = `记录 ${record.id} - ${formatHistoryDescription(record.description)}`
    currentHistoryRecord.value = record
    historyViewDialog.value = true
  }

  const showExecuteDialog = async (record) => {
    if (!record) return
    executeRecord.value = record
    selectedExecuteConnectionId.value = ''
    await loadDbConnections()
    const matched = dbConnections.value.filter((conn) => conn.db_type === record.db_type)
    if (matched.length > 0) {
      selectedExecuteConnectionId.value = matched[0].id
    }
    executeDialogVisible.value = true
  }

  const refreshCurrentHistoryRecord = () => {
    if (!currentHistoryRecord.value) return
    const latest = historyList.value.find((item) => item.id === currentHistoryRecord.value.id)
    if (latest) {
      currentHistoryRecord.value = latest
      currentHistoryDDL.value = latest.ddl
    }
  }

  const executeHistoryDDL = async () => {
    if (!executeRecord.value || !selectedExecuteConnectionId.value) return
    const connection = dbConnections.value.find((conn) => conn.id === selectedExecuteConnectionId.value)
    try {
      await ElMessageBox.confirm(`确认使用「${connection?.name || ''}」执行该历史SQL建表吗？`, '确认建表', {
        type: 'warning',
      })
    } catch {
      return
    }

    executingHistoryDDL.value = true
    try {
      const response = await executeDdlHistory(executeRecord.value.id, {
        connection_id: selectedExecuteConnectionId.value,
      })
      if (response.data.code === 0) {
        ElMessage.success(response.data.message || '建表执行成功')
        executeDialogVisible.value = false
        await loadHistory()
        refreshCurrentHistoryRecord()
      } else {
        ElMessage.error(response.data.message || '建表执行失败')
        await loadHistory()
        refreshCurrentHistoryRecord()
      }
    } catch {
      ElMessage.error('建表执行失败')
    } finally {
      executingHistoryDDL.value = false
    }
  }

  const copyAllDDL = async () => {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(currentHistoryDDL.value)
        ElMessage.success('已复制到剪贴板')
      } else {
        const textArea = document.createElement('textarea')
        textArea.value = currentHistoryDDL.value
        textArea.style.position = 'fixed'
        textArea.style.left = '-9999px'
        textArea.style.top = '-9999px'
        document.body.appendChild(textArea)
        textArea.focus()
        textArea.select()
        try {
          document.execCommand('copy')
          ElMessage.success('已复制到剪贴板')
        } catch {
          ElMessage.error('复制失败，请手动复制')
        }
        document.body.removeChild(textArea)
      }
    } catch (error) {
      console.error('复制失败:', error)
      ElMessage.error('复制失败，请手动复制')
    }
  }

  const downloadHistoryDDL = async (recordId) => {
    try {
      const response = await downloadDdlHistory(recordId)
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `ddl_${recordId}.sql`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      ElMessage.success('SQL文件下载成功')
    } catch (error) {
      ElMessage.error('下载失败')
      console.error(error)
    }
  }

  const deleteHistoryRecord = async (recordId) => {
    ElMessageBox.confirm('确定要删除这条记录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
      .then(async () => {
        try {
          await deleteDdlHistory(recordId)
          ElMessage.success('删除成功')
          loadHistory()
        } catch {
          ElMessage.error('删除失败')
        }
      })
      .catch(() => {
        ElMessage.info('已取消删除')
      })
  }

  const clearAllHistory = () => {
    ElMessageBox.confirm('确定要清空所有历史记录吗？此操作不可恢复！', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'danger',
    })
      .then(async () => {
        for (const record of historyList.value) {
          try {
            await deleteDdlHistory(record.id)
          } catch (e) {
            console.error(e)
          }
        }
        historyList.value = []
        ElMessage.success('清空成功')
      })
      .catch(() => {
        ElMessage.info('已取消清空')
      })
  }

  const renderMarkdown = (text) => {
    if (!text) return ''

    let html = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

    html = html.replace(/^##### (.+)$/gm, '<h5>$1</h5>')
    html = html.replace(/^#### (.+)$/gm, '<h4>$1</h4>')
    html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>')
    html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>')
    html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>')

    html = html.replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>')

    html = processTables(html)

    html = processLists(html)

    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>')
    html = html.replace(/~~(.+?)~~/g, '<s>$1</s>')
    html = html.replace(/__(.+?)__/g, '<u>$1</u>')

    html = html.replace(/`([^`]+)`/g, '<code>$1</code>')
    html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, '<pre class="code-block"><code>$2</code></pre>')

    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>')
    html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, '<img src="$2" alt="$1" />')

    html = html.replace(/\n/g, '<br>')

    html = html.replace(/<\/?(ul|ol|li|table|tr|td|th|pre|blockquote)><br>/g, '</$1>')
    html = html.replace(/<br><(ul|ol|li|table|tr|td|th|pre|blockquote)/g, '<$1')

    return html
  }

  const processLists = (html) => {
    const lines = html.split('\n')
    let result = []
    let inUnorderedList = false
    let inOrderedList = false

    for (let line of lines) {
      const unorderedMatch = line.match(/^(\s*)- (.+)$/)
      const orderedMatch = line.match(/^(\s*)\d+\. (.+)$/)

      if (unorderedMatch) {
        if (!inUnorderedList) {
          result.push('<ul>')
          inUnorderedList = true
        }
        if (inOrderedList) {
          result.push('</ol>')
          inOrderedList = false
        }
        result.push(`<li>${unorderedMatch[2]}</li>`)
      } else if (orderedMatch) {
        if (!inOrderedList) {
          result.push('<ol>')
          inOrderedList = true
        }
        if (inUnorderedList) {
          result.push('</ul>')
          inUnorderedList = false
        }
        result.push(`<li>${orderedMatch[2]}</li>`)
      } else {
        if (inUnorderedList) {
          result.push('</ul>')
          inUnorderedList = false
        }
        if (inOrderedList) {
          result.push('</ol>')
          inOrderedList = false
        }
        result.push(line)
      }
    }

    if (inUnorderedList) {
      result.push('</ul>')
    }
    if (inOrderedList) {
      result.push('</ol>')
    }

    return result.join('\n')
  }

  const processTables = (html) => {
    const lines = html.split('\n')
    let result = []
    let inTable = false
    let headerRow = []

    for (let line of lines) {
      const trimmedLine = line.trimStart()
      const hasPipe = trimmedLine.includes('|')

      if (hasPipe && trimmedLine.match(/^\s*\|.*\|/)) {
        if (!inTable) {
          result.push('<table class="markdown-table">')
          inTable = true
          headerRow = []
        }

        const content = trimmedLine.replace(/^\s*\|/, '').replace(/\|$/, '')
        const parts = content
          .split('|')
          .map((p) => p.trim())
          .filter((p) => p)

        const isSeparator = parts.every((p) => p.replace(/\s/g, '').match(/^-+$/))

        if (isSeparator) {
          if (headerRow.length > 0) {
            result.push('<thead><tr><th>' + headerRow.join('</th><th>') + '</th></tr></thead><tbody>')
            headerRow = []
          }
        } else if (headerRow.length === 0 && !inTable) {
          headerRow = parts
        } else {
          result.push('<tr><td>' + parts.join('</td><td>') + '</td></tr>')
        }
      } else {
        if (inTable) {
          if (headerRow.length > 0) {
            result.push('<thead><tr><th>' + headerRow.join('</th><th>') + '</th></tr></thead><tbody>')
            headerRow = []
          }
          result.push('</tbody></table>')
          inTable = false
        }
        result.push(line)
      }
    }

    if (inTable) {
      if (headerRow.length > 0) {
        result.push('<thead><tr><th>' + headerRow.join('</th><th>') + '</th></tr></thead><tbody>')
      }
      result.push('</tbody></table>')
    }

    return result.join('\n')
  }

  const extractRootArray = (response) => {
    const payload = response?.data
    if (payload?.code === 0 && Array.isArray(payload.data)) return payload.data
    if (Array.isArray(payload)) return payload
    return []
  }

  const loadGovernanceData = async () => {
    const [standardResult, historicalResult] = await Promise.allSettled([
      getStandardRoots().catch(() => getWordRoots()),
      getHistoricalRoots(),
    ])

    if (standardResult.status === 'fulfilled') {
      standardRoots.value = extractRootArray(standardResult.value).map(normalizeRootItem)
    } else {
      console.error('加载标准词根失败:', standardResult.reason)
      standardRoots.value = []
    }

    if (historicalResult.status === 'fulfilled') {
      historicalRoots.value = extractRootArray(historicalResult.value).map(normalizeRootItem)
    } else {
      console.error('加载历史词根失败:', historicalResult.reason)
      historicalRoots.value = []
    }
  }

  const runGovernance = async () => {
    if (!llmConfig.apiKey) {
      ElMessage.warning('请先在基础配置中填写可用的 LLM API Key')
      return
    }

    const taskId = window.crypto?.randomUUID?.() || `gov-${Date.now()}-${Math.random().toString(16).slice(2)}`
    governanceRunning.value = true
    governanceTaskId.value = taskId
    governanceStartedAt.value = Date.now()
    governanceElapsedMs.value = 0
    governanceStats.rawCount = historicalRoots.value.length
    governanceStats.preparedCount = 0
    governanceStats.filteredCount = 0
    governanceStats.excludedStandardCount = 0
    governanceStats.standardRootCount = standardRoots.value.length
    governanceStats.candidateCount = 0
    governanceStats.promptLength = 0
    governanceStats.llmElapsedMs = 0
    governanceStats.chunkCount = 0
    governanceStats.requestedWorkers = batchMaxWorkers.value
    governanceStats.actualWorkers = 0
    governanceStats.completedChunks = 0
    governanceStats.currentChunk = 0
    governanceStats.activeChunksText = ''
    governanceActiveStep.value = 0
    governanceStatusText.value = '第 1/7 步：加载历史词根'
    governanceDetailText.value = '正在刷新历史词根与标准词根数据'
    startGovernanceHeartbeat()
    try {
      await loadGovernanceData()
      governanceStats.rawCount = historicalRoots.value.length

      governanceActiveStep.value = 1
      governanceStatusText.value = '第 2/7 步：清洗去重'
      {
        const filterStats = estimateGovernanceFilterStats(historicalRoots.value, standardRoots.value)
        governanceStats.preparedCount = filterStats.preparedCount
        governanceStats.filteredCount = filterStats.filteredCount
        governanceStats.excludedStandardCount = filterStats.excludedStandardCount
        governanceStats.standardRootCount = filterStats.standardRootCount
      }
      governanceDetailText.value = `已加载 ${governanceStats.rawCount} 条历史词根，去重后 ${governanceStats.preparedCount} 条，剔除标准已存在 ${governanceStats.excludedStandardCount} 条，剩余 ${governanceStats.filteredCount} 条待治理`

      governanceActiveStep.value = 2
      governanceStatusText.value = '第 3/7 步：构建治理提示词'
      governanceDetailText.value = `正在为剩余 ${governanceStats.filteredCount} 条待治理词根整理业务域、中文名称、全称词根、缩写词根等上下文`

      governanceActiveStep.value = 3
      governanceStatusText.value = '第 4/7 步：发送模型请求'
      governanceDetailText.value = `准备调用模型 ${llmConfig.model} 发起词根治理`

      governanceActiveStep.value = 4
      governanceStatusText.value = '第 5/7 步：等待模型响应'
      governanceDetailText.value = '已发出治理请求，正在等待模型返回归并结果'
      const estimatedChunkCount = governanceStats.filteredCount > 0 ? Math.ceil(governanceStats.filteredCount / 50) : 0
      governanceStats.chunkCount = estimatedChunkCount
      governanceStats.actualWorkers = estimatedChunkCount > 0 ? Math.min(estimatedChunkCount, batchMaxWorkers.value) : 0
      startGovernanceProgressPolling(taskId)
      const response = await runGovernanceApi({
        llm_config: {
          api_key: llmConfig.apiKey,
          api_url: llmConfig.apiUrl,
          model: llmConfig.model,
          temperature: llmConfig.temperature,
          abbr_max_len: llmConfig.abbrMaxLen,
          industry_context: llmConfig.industryContext || '',
        },
        max_workers: batchMaxWorkers.value,
        task_id: taskId,
      })

      governanceActiveStep.value = 5
      governanceStatusText.value = '第 6/7 步：解析治理结果'
      governanceDetailText.value = '模型已返回结果，正在解析 JSON 并标准化字段'
      if (response.data.code === 0) {
        governanceCandidates.value = Array.isArray(response.data.data)
          ? response.data.data.map((item) => ({
              ...normalizeRootItem(item),
              governance_status: item.governance_status || '',
            }))
          : []
        governanceActiveStep.value = 6
        governanceStats.rawCount = response.data.meta?.raw_root_count ?? governanceStats.rawCount
        governanceStats.preparedCount = response.data.meta?.prepared_root_count ?? governanceStats.preparedCount
        governanceStats.filteredCount = response.data.meta?.filtered_root_count ?? governanceStats.filteredCount
        governanceStats.excludedStandardCount =
          response.data.meta?.excluded_standard_count ?? governanceStats.excludedStandardCount
        governanceStats.standardRootCount = response.data.meta?.standard_root_count ?? governanceStats.standardRootCount
        governanceStats.promptLength = response.data.meta?.prompt_length ?? 0
        governanceStats.candidateCount = response.data.meta?.final_candidate_count ?? governanceCandidates.value.length
        governanceStats.llmElapsedMs = response.data.meta?.llm_elapsed_ms ?? 0
        governanceStats.chunkCount = response.data.meta?.chunk_count ?? governanceStats.chunkCount
        governanceStats.requestedWorkers = response.data.meta?.requested_workers ?? governanceStats.requestedWorkers
        governanceStats.actualWorkers = response.data.meta?.actual_workers ?? governanceStats.actualWorkers
        governanceStats.completedChunks = response.data.meta?.chunk_count ?? governanceStats.completedChunks
        governanceStats.currentChunk = response.data.meta?.chunk_count ?? governanceStats.currentChunk
        governanceStats.activeChunksText = ''
        governanceElapsedMs.value = response.data.meta?.elapsed_ms ?? Date.now() - governanceStartedAt.value
        governanceStatusText.value = `治理完成，生成 ${governanceCandidates.value.length} 条候选标准词根`
        governanceDetailText.value =
          governanceStats.chunkCount > 0
            ? `已剔除标准已存在 ${governanceStats.excludedStandardCount} 条，实际治理 ${governanceStats.filteredCount} 条，共 ${governanceStats.chunkCount} 批，并发 ${governanceStats.actualWorkers} 个线程，最终提示词长度 ${governanceStats.promptLength} 字符，模型耗时 ${formatDuration(governanceStats.llmElapsedMs)}`
            : `历史词根已被现有标准词根覆盖，已剔除 ${governanceStats.excludedStandardCount} 条，无需再调用模型`
        ElMessage.success(response.data.message || '词根治理完成')
      } else {
        governanceStatusText.value = '词根治理失败'
        governanceDetailText.value = '治理请求已返回，但服务端未生成有效候选结果'
        ElMessage.error(response.data.message || '词根治理失败')
      }
    } catch (error) {
      governanceStatusText.value = '词根治理失败'
      governanceDetailText.value = error.response?.data?.detail || error.message || '治理过程中发生异常'
      ElMessage.error(error.response?.data?.detail || error.message || '词根治理失败')
    } finally {
      governanceRunning.value = false
      governanceElapsedMs.value = Date.now() - governanceStartedAt.value
      stopGovernanceHeartbeat()
    }
  }

  const applyGovernance = async () => {
    if (governanceCandidates.value.length === 0) {
      ElMessage.warning('当前没有可应用的治理结果')
      return
    }

    try {
      const response = await applyGovernanceApi(governanceCandidates.value)
      if (response.data.code === 0) {
        standardRoots.value = Array.isArray(response.data.data) ? response.data.data.map(normalizeRootItem) : []
        governanceCandidates.value = []
        await loadGovernanceData()
        ElMessage.success('治理结果已写入标准词根')
      } else {
        ElMessage.error(response.data.message || '应用治理结果失败')
      }
    } catch (error) {
      ElMessage.error(error.response?.data?.detail || error.message || '应用治理结果失败')
    }
  }

  const loadHistoricalRoots = async () => {
    try {
      const response = await getHistoricalRoots()
      if (response.data.code === 0) {
        historicalRoots.value = response.data.data || []
      }
    } catch (error) {
      console.error('加载历史词根失败:', error)
    }
  }

  const showAddRootDialog = (target = 'historical') => {
    addRootTarget.value = target
    addRootDialogVisible.value = true
    addRootForm.businessDomain = ''
    addRootForm.domainCode = ''
    addRootForm.chineseName = ''
    addRootForm.fullRoot = ''
    addRootForm.abbrRoot = ''
    addRootForm.recommendedType = ''
  }

  const addRoot = async () => {
    if (!addRootForm.chineseName) {
      ElMessage.warning('请填写中文名称')
      return
    }
    const newRoot = normalizeRootItem({
      business_domain: addRootForm.businessDomain,
      domain_code: addRootForm.domainCode,
      chinese_name: addRootForm.chineseName,
      full_root: addRootForm.fullRoot,
      abbr_root: addRootForm.abbrRoot,
      recommended_type: addRootForm.recommendedType,
    })
    try {
      if (addRootTarget.value === 'standard') {
        const mergedRoots = mergeRootLists(standardRoots.value, [newRoot])
        await saveStandardRoots(mergedRoots, '标准词根添加成功')
      } else {
        await saveHistoricalRootsApi([...historicalRoots.value, newRoot])
        await loadGovernanceData()
        ElMessage.success('词根添加成功')
      }
      addRootDialogVisible.value = false
    } catch {
      ElMessage.error('添加失败')
    }
  }

  const saveHistoricalRoots = async () => {
    if (historicalRoots.value.length === 0) {
      ElMessage.warning('没有可保存的词根')
      return
    }
    try {
      await saveHistoricalRootsApi(historicalRoots.value)
      ElMessage.success('历史词根保存成功')
    } catch (error) {
      ElMessage.error('保存失败: ' + (error.message || '未知错误'))
    }
  }

  const removeHistoricalRoot = async (root) => {
    const index = historicalRoots.value.findIndex((r) => r === root)
    if (index === -1) return
    const removed = historicalRoots.value.splice(index, 1)[0]
    try {
      await saveHistoricalRootsApi(historicalRoots.value)
    } catch {
      historicalRoots.value.splice(index, 0, removed)
      ElMessage.error('删除失败')
    }
  }

  const editHistoricalRoot = (root) => {
    editHistoricalRootIndex.value = historicalRoots.value.findIndex((item) => item === root)
    Object.assign(editingRoot, normalizeRootItem(root))
    editRootDialogVisible.value = true
  }

  const editStandardRoot = (root) => {
    const normalized = normalizeRootItem(root)
    editingStandardRootId.value = normalized.root_id
    Object.assign(editingStandardRoot, normalized)
    standardRootEditDialogVisible.value = true
  }

  const showStandardRootHistory = (root) => {
    const normalized = normalizeRootItem(root)
    currentStandardRootTitle.value = `修改记录 - ${normalized.chinese_name || normalized.full_root || '标准词根'}`
    currentStandardRootHistory.value = Array.isArray(normalized.change_history)
      ? [...normalized.change_history].reverse()
      : []
    standardRootHistoryDialogVisible.value = true
  }

  const saveHistoricalRootEdit = async () => {
    if (!editingRoot.chinese_name) {
      ElMessage.warning('中文名称不能为空')
      return
    }
    const index = editHistoricalRootIndex.value
    if (index !== -1) {
      historicalRoots.value[index] = normalizeRootItem(editingRoot)
      try {
        await saveHistoricalRootsApi(historicalRoots.value)
        editRootDialogVisible.value = false
        editHistoricalRootIndex.value = -1
        ElMessage.success('保存成功')
      } catch {
        ElMessage.error('保存失败')
      }
    }
  }

  const saveStandardRootEdit = async () => {
    if (!editingStandardRoot.chinese_name) {
      ElMessage.warning('中文名称不能为空')
      return
    }
    if (!editingStandardRootId.value) {
      ElMessage.error('标准词根标识缺失')
      return
    }
    try {
      const payload = normalizeRootItem(editingStandardRoot)
      const response = await updateStandardRootApi(editingStandardRootId.value, payload)
      if (response.data.code === 0) {
        const updated = normalizeRootItem(response.data.data || payload)
        const index = standardRoots.value.findIndex((item) => item.root_id === editingStandardRootId.value)
        if (index !== -1) {
          standardRoots.value[index] = updated
        }
        standardRootEditDialogVisible.value = false
        await loadGovernanceData()
        ElMessage.success('标准词根更新成功')
      } else {
        ElMessage.error(response.data.message || '标准词根更新失败')
      }
    } catch (error) {
      ElMessage.error(
        error.response?.data?.detail || error.response?.data?.message || error.message || '标准词根更新失败',
      )
    }
  }

  const removeStandardRoot = async (root) => {
    const normalized = normalizeRootItem(root)
    if (!normalized.root_id) {
      ElMessage.error('标准词根标识缺失')
      return
    }
    try {
      await deleteStandardRootApi(normalized.root_id)
      await loadGovernanceData()
      ElMessage.success('标准词根删除成功')
    } catch (error) {
      ElMessage.error(
        error.response?.data?.detail || error.response?.data?.message || error.message || '标准词根删除失败',
      )
    }
  }

  const clearHistoricalRoots = async () => {
    try {
      await clearHistoricalRootsApi()
      historicalRoots.value = []
      ElMessage.success('历史词根已清除')
    } catch {
      ElMessage.error('清除失败')
    }
  }

  const copySQL = async () => {
    if (!generatedSQL.value) return
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(generatedSQL.value)
        ElMessage.success('SQL 已复制到剪贴板')
      } else {
        const textArea = document.createElement('textarea')
        textArea.value = generatedSQL.value
        textArea.style.position = 'fixed'
        textArea.style.left = '-9999px'
        textArea.style.top = '-9999px'
        document.body.appendChild(textArea)
        textArea.focus()
        textArea.select()
        try {
          document.execCommand('copy')
          ElMessage.success('SQL 已复制到剪贴板')
        } catch {
          ElMessage.error('复制失败，请手动复制')
        }
        document.body.removeChild(textArea)
      }
    } catch (error) {
      console.error('复制失败:', error)
      ElMessage.error('复制失败，请手动复制')
    }
  }

  const generateDDL = async () => {
    if (!llmConfig.apiKey) {
      ElMessage.warning('请先配置 LLM API Key')
      return
    }
    if (!description.value.trim()) {
      ElMessage.warning('请输入建表需求')
      return
    }

    generating.value = true
    generateStartTime.value = Date.now()
    generateDuration.value = 0
    currentDuration.value = 0

    if (timerInterval) {
      clearInterval(timerInterval)
    }
    timerInterval = setInterval(() => {
      currentDuration.value = Date.now() - generateStartTime.value
    }, 100)

    try {
      const response = await generateSingleDdl({
        llm_config: {
          api_key: llmConfig.apiKey,
          api_url: llmConfig.apiUrl,
          model: llmConfig.model,
          temperature: llmConfig.temperature,
          abbr_max_len: llmConfig.abbrMaxLen,
          industry_context: llmConfig.industryContext || '',
        },
        word_roots_input: {
          type: 'text',
          content: '',
        },
        standards_input: {
          type: 'text',
          content: '',
        },
        description: description.value,
        db_type: dbType.value,
        root_match_priority: rootMatchPriority.value,
        identifier_case: identifierCase.value,
        history_roots: [],
        enable_validation: enableValidation.value,
      })

      const responseData = response.data || {}
      console.log('完整响应数据:', responseData)

      // 更健壮的DDL内容获取逻辑
      let ddlContent = ''
      if (responseData && typeof responseData === 'object') {
        ddlContent = responseData.data || ''
      }
      if (!ddlContent && responseData && typeof responseData === 'string') {
        ddlContent = responseData
      }
      console.log('提取的DDL内容:', ddlContent)
      generatedSQL.value = ddlContent

      if (responseData.code === 0 || ddlContent) {
        if (responseData.violations && responseData.violations.length > 0) {
          const errorCount = responseData.violations.filter((v) => v.level === 'error').length
          const warnCount = responseData.violations.length - errorCount
          let msg = `生成完成，但存在 ${responseData.violations.length} 个违规`
          if (errorCount > 0) msg += `（${errorCount} 个错误`
          if (warnCount > 0) msg += `，${warnCount} 个警告`
          if (errorCount > 0) msg += `）`
          ElMessage.warning(msg)

          responseData.violations.forEach((v, i) => {
            console.log(`[${i + 1}] [${v.level}] ${v.rule}: ${v.message}`)
          })
        } else {
          ElMessage.success('DDL 生成成功')
        }

        if (responseData.extracted_roots && responseData.extracted_roots.length > 0) {
          singleNewRoots.value = responseData.extracted_roots
          ElMessage.info(`检测到 ${responseData.extracted_roots.length} 个新词根，请查看下方区域并手动保存`)
        } else {
          singleNewRoots.value = []
        }

        await loadGovernanceData()
      } else {
        singleNewRoots.value = []
        ElMessage.error(responseData.message || '生成失败')
      }
    } catch (error) {
      singleNewRoots.value = []
      ElMessage.error('请求异常: ' + (error.message || '未知错误'))
    } finally {
      generating.value = false
      if (timerInterval) {
        clearInterval(timerInterval)
        timerInterval = null
      }
      generateDuration.value = Date.now() - generateStartTime.value
      currentDuration.value = generateDuration.value
    }
  }

  watch(activeMenu, (menu) => {
    if (menu === 'governance') {
      loadGovernanceData()
    }
  })

  onMounted(() => {
    loadConfigs()
    loadProjectConfig()
    loadStandards()
    loadPromptSegments()
    loadHistory()
    loadDbConnections()
    loadGovernanceData()
  })

  return {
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
  }
}
