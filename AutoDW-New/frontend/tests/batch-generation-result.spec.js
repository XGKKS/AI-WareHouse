import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BatchGenerationResult from '../src/modules/generation/BatchGenerationResult.vue'

const result = {
  success_count: 1,
  error_count: 0,
  full_ddl: 'CREATE TABLE ods_order ();',
  validation_info: { violations: [{ level: 'warning', message: '字段缺少注释' }] },
}

describe('BatchGenerationResult', () => {
  it('forwards output actions and root search updates to the parent workflow', async () => {
    const wrapper = mount(BatchGenerationResult, {
      props: {
        batchResult: result,
        batchNewRoots: [{ chinese_name: '订单号' }],
        filteredBatchNewRoots: [{ chinese_name: '订单号' }],
        showViolations: false,
        highlightSql: (sql) => sql,
      },
      global: {
        stubs: {
          'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
          'el-tag': true,
          'el-input': { template: '<input @input="$emit(\'update:modelValue\', $event.target.value)" />' },
          'el-table': true,
          'el-table-column': true,
          'el-empty': true,
        },
      },
    })

    const buttons = wrapper.findAll('button')
    await buttons[0].trigger('click')
    await buttons[2].trigger('click')
    await wrapper.find('input').setValue('订单')

    expect(wrapper.emitted('copy')).toBeTruthy()
    expect(wrapper.emitted('toggle-violations')).toBeTruthy()
    expect(wrapper.emitted('update:batchNewRootSearchQuery')).toEqual([['订单']])
  })
})
