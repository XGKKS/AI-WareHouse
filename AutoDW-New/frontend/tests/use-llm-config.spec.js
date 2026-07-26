import { nextTick, reactive } from 'vue'
import { describe, expect, it, vi } from 'vitest'

vi.mock('../src/api/workspace', () => ({ testLlmConnection: vi.fn() }))
vi.mock('element-plus/es/components/message/index.mjs', () => ({
  ElMessage: { error: vi.fn(), success: vi.fn(), warning: vi.fn() },
}))
vi.mock('element-plus/es/components/message-box/index.mjs', () => ({ ElMessageBox: { confirm: vi.fn() } }))

import { ElMessage } from 'element-plus/es/components/message/index.mjs'
import { useLlmConfig } from '../src/composables/useLlmConfig'

const encodeKey = (value) => `encoded:${value}`
const decodeKey = (value) => value.replace('encoded:', '')
const createConfig = () =>
  useLlmConfig({
    llmConfig: reactive({
      apiKey: 'key',
      apiUrl: 'https://api.example.com',
      model: 'model-a',
      temperature: 0.3,
      abbrMaxLen: 4,
    }),
    normalizeAbbrMaxLen: (value) => Number(value),
    encodeKey,
    decodeKey,
  })

describe('useLlmConfig', () => {
  it('loads the default saved configuration into the shared config object', async () => {
    localStorage.setItem(
      'llm_configs',
      JSON.stringify([
        { name: '默认', apiKey: 'encoded:saved', apiUrl: 'https://saved', model: 'saved-model', isDefault: true },
      ]),
    )
    const config = createConfig()

    config.loadConfigs()
    await nextTick()

    expect(config.selectedConfig.value).toBe('默认')
    expect(config.apiKeySaved.value).toBe(true)
  })

  it('saves a named configuration to local storage', () => {
    const config = createConfig()
    config.showSaveAsDialog()
    config.saveForm.name = '本地配置'
    config.saveLlmConfigAs()

    expect(JSON.parse(localStorage.getItem('llm_configs'))[0]).toMatchObject({
      name: '本地配置',
      apiKey: 'encoded:key',
    })
    expect(ElMessage.success).toHaveBeenCalledWith('LLM 配置另存成功')
  })

  it('requires an API key before testing a connection', async () => {
    const config = createConfig()
    config.resetApiKey()

    await config.testConnection()

    expect(ElMessage.warning).toHaveBeenCalledWith('请输入 API Key')
  })
})
