import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import GovernanceWorkbench from '../src/modules/governance/GovernanceWorkbench.vue'

const props = {
  governanceRunning: false,
  governanceCandidates: [],
  governanceStats: {},
  governanceElapsedText: '0 秒',
  governanceMilestoneTitles: ['加载历史词根'],
  governanceActiveStep: 0,
  standardRoots: [],
  historicalRoots: [],
  filteredHistoricalRoots: [],
  filteredStandardRoots: [],
}

describe('GovernanceWorkbench', () => {
  it('forwards governance actions and standard root search changes to the parent workflow', async () => {
    const wrapper = mount(GovernanceWorkbench, {
      props,
      global: {
        stubs: {
          'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
          'el-tag': true,
          'el-input': { template: '<input @input="$emit(\'update:modelValue\', $event.target.value)" />' },
          'el-upload': true,
          'el-table': true,
          'el-table-column': true,
        },
      },
    })

    await wrapper.find('button').trigger('click')
    await wrapper.find('input').setValue('订单')

    expect(wrapper.emitted('run')).toBeTruthy()
    expect(wrapper.emitted('update:standardRootSearchQuery')).toEqual([['订单']])
  })
})
