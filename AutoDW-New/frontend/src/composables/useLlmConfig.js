import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index.mjs'
import { ElMessageBox } from 'element-plus/es/components/message-box/index.mjs'
import { testLlmConnection } from '../api/workspace'

const LLM_CONFIGS_STORAGE_KEY = 'llm_configs'
const PROJECT_CONFIG_STORAGE_KEY = 'project_basic_config'

export function useLlmConfig({ llmConfig, normalizeAbbrMaxLen, encodeKey, decodeKey }) {
  const selectedConfig = ref('')
  const savedConfigs = ref([])
  const operatorName = ref('')
  const testing = ref(false)
  const apiKeySaved = ref(false)
  const saveDialogVisible = ref(false)
  const saveForm = reactive({ name: '', isDefault: false })

  const applyConfig = (config) => {
    if (config.apiKey) {
      llmConfig.apiKey = decodeKey(config.apiKey)
      apiKeySaved.value = true
    } else {
      llmConfig.apiKey = ''
      apiKeySaved.value = false
    }
    llmConfig.apiUrl = config.apiUrl
    llmConfig.model = config.model
    llmConfig.temperature = config.temperature !== undefined ? config.temperature : 0.3
  }

  const loadConfigs = () => {
    const rawConfigs = localStorage.getItem(LLM_CONFIGS_STORAGE_KEY)
    if (!rawConfigs) return
    try {
      savedConfigs.value = JSON.parse(rawConfigs)
      const defaultConfig = savedConfigs.value.find((config) => config.isDefault) || savedConfigs.value[0]
      if (defaultConfig) selectedConfig.value = defaultConfig.name
    } catch {
      savedConfigs.value = []
      ElMessage.error('加载 LLM 配置失败')
    }
  }

  const loadProjectConfig = () => {
    const rawProjectConfig = localStorage.getItem(PROJECT_CONFIG_STORAGE_KEY)
    if (!rawProjectConfig) return
    try {
      const projectConfig = JSON.parse(rawProjectConfig)
      llmConfig.abbrMaxLen =
        projectConfig.abbrMaxLen !== undefined ? normalizeAbbrMaxLen(projectConfig.abbrMaxLen) : llmConfig.abbrMaxLen
      llmConfig.industryContext = projectConfig.industryContext || ''
      operatorName.value = projectConfig.operatorName || ''
    } catch {
      ElMessage.error('加载项目配置失败')
    }
  }

  const saveConfigs = () => localStorage.setItem(LLM_CONFIGS_STORAGE_KEY, JSON.stringify(savedConfigs.value))

  const resetApiKey = () => {
    apiKeySaved.value = false
    llmConfig.apiKey = ''
  }

  const showSaveAsDialog = () => {
    if (!llmConfig.apiKey && !apiKeySaved.value) {
      ElMessage.warning('请先输入 API Key')
      return
    }
    if (!llmConfig.apiUrl || !llmConfig.model) {
      ElMessage.warning('请先填写完整的 LLM 配置')
      return
    }
    saveForm.name = ''
    saveForm.isDefault = false
    saveDialogVisible.value = true
  }

  const buildPayload = (name, isDefault = false) => ({
    name,
    apiKey: encodeKey(llmConfig.apiKey),
    apiUrl: llmConfig.apiUrl,
    model: llmConfig.model,
    temperature: llmConfig.temperature,
    isDefault,
  })

  const saveCurrentLlmConfig = () => {
    const existingIndex = savedConfigs.value.findIndex((config) => config.name === selectedConfig.value)
    if (!selectedConfig.value || existingIndex < 0) {
      showSaveAsDialog()
      return
    }
    const existing = savedConfigs.value[existingIndex]
    savedConfigs.value[existingIndex] = buildPayload(existing.name, !!existing.isDefault)
    saveConfigs()
    apiKeySaved.value = true
    ElMessage.success(`LLM 配置「${existing.name}」已保存`)
  }

  const saveLlmConfigAs = () => {
    if (!saveForm.name) {
      ElMessage.warning('请输入配置名称')
      return
    }
    if (saveForm.isDefault) savedConfigs.value.forEach((config) => (config.isDefault = false))
    const config = buildPayload(saveForm.name, saveForm.isDefault)
    const existingIndex = savedConfigs.value.findIndex((item) => item.name === config.name)
    if (existingIndex >= 0) savedConfigs.value[existingIndex] = config
    else savedConfigs.value.push(config)
    saveConfigs()
    selectedConfig.value = config.name
    apiKeySaved.value = true
    llmConfig.apiKey = decodeKey(config.apiKey)
    saveDialogVisible.value = false
    ElMessage.success('LLM 配置另存成功')
  }

  const saveProjectConfig = () => {
    localStorage.setItem(
      PROJECT_CONFIG_STORAGE_KEY,
      JSON.stringify({
        abbrMaxLen: normalizeAbbrMaxLen(llmConfig.abbrMaxLen),
        industryContext: llmConfig.industryContext || '',
        operatorName: operatorName.value || '',
      }),
    )
    ElMessage.success('项目配置保存成功')
  }

  const setAsDefault = () => {
    if (!selectedConfig.value) return
    savedConfigs.value.forEach((config) => (config.isDefault = false))
    const config = savedConfigs.value.find((item) => item.name === selectedConfig.value)
    if (!config) return
    config.isDefault = true
    saveConfigs()
    ElMessage.success(`已将 "${config.name}" 设为默认配置`)
  }

  const deleteConfig = async () => {
    if (!selectedConfig.value) return
    try {
      await ElMessageBox.confirm('确定要删除该配置吗？', '提示', { type: 'warning' })
      savedConfigs.value = savedConfigs.value.filter((config) => config.name !== selectedConfig.value)
      saveConfigs()
      selectedConfig.value = ''
      ElMessage.success('配置已删除')
    } catch {
      return
    }
  }

  const testConnection = async () => {
    if (!llmConfig.apiKey) {
      ElMessage.warning('请输入 API Key')
      return
    }
    testing.value = true
    try {
      const response = await testLlmConnection({
        api_key: llmConfig.apiKey,
        api_url: llmConfig.apiUrl,
        model: llmConfig.model,
      })
      response.data.code === 0 ? ElMessage.success('连接成功') : ElMessage.error(response.data.message || '连接失败')
    } catch (error) {
      ElMessage.error(`连接异常: ${error.message || '未知错误'}`)
    } finally {
      testing.value = false
    }
  }

  watch(selectedConfig, (name) => {
    const config = savedConfigs.value.find((item) => item.name === name)
    if (config) applyConfig(config)
  })

  return {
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
  }
}
