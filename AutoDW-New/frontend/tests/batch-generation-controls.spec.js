import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BatchGenerationControls from '../src/modules/generation/BatchGenerationControls.vue'

const mountControls = () =>
  mount(BatchGenerationControls, {
    props: {
      generationMode: 'text',
      description: '创建订单表',
      batchGenerating: false,
      parsedBatchTables: [],
      batchDbType: 'mysql',
      batchRootPriority: 'abbr',
      batchCutMode: 'accurate',
      batchEnableValidation: true,
      batchMaxWorkers: 5,
      identifierCase: 'upper',
      identifierCaseOptions: [{ label: '全部大写', value: 'upper' }],
      apiKey: 'test-key',
      hasBatchFile: false,
    },
    global: {
      stubs: {
        'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
        'el-input': true,
        'el-upload': true,
        'el-table': true,
        'el-table-column': true,
        'el-empty': true,
        'el-select': true,
        'el-option': true,
        'el-switch': true,
        'el-segmented': true,
      },
    },
  })

describe('BatchGenerationControls', () => {
  it('emits mode and generation commands to the parent workflow', async () => {
    const wrapper = mountControls()
    const modeButtons = wrapper.findAll('.generation-segment button')

    await modeButtons[1].trigger('click')
    await wrapper.find('.generation-action-row button').trigger('click')

    expect(wrapper.emitted('update:generationMode')).toEqual([['excel']])
    expect(wrapper.emitted('start')).toBeTruthy()
  })
})
