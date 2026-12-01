import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import SingleTableGenerationWorkbench from '../src/modules/generation/SingleTableGenerationWorkbench.vue'

const mountWorkbench = (props = {}) =>
  mount(SingleTableGenerationWorkbench, {
    props: {
      rootMatchPriority: 'abbr',
      dbType: 'mysql',
      enableValidation: true,
      description: '创建订单表',
      generatedSql: 'CREATE TABLE orders (id BIGINT);',
      generating: false,
      generateDuration: 1200,
      currentDuration: 1200,
      newRoots: [{ chinese_name: '订单' }],
      formatDuration: (duration) => `${duration}ms`,
      highlightSql: (sql) => sql,
      ...props,
    },
    global: {
      stubs: {
        'el-card': { template: '<section><slot name="header" /><slot /></section>' },
        'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
        'el-tag': { template: '<span><slot /></span>' },
        'el-input': true,
        'el-select': true,
        'el-option': true,
        'el-switch': true,
        'el-table': true,
        'el-table-column': true,
        'el-empty': true,
      },
    },
  })

describe('SingleTableGenerationWorkbench', () => {
  it('renders generated DDL and emits parent-owned commands', async () => {
    const wrapper = mountWorkbench()

    await wrapper.find('.generate-btn').trigger('click')
    await wrapper.find('.save-roots-btn').trigger('click')
    await wrapper.findAll('button').at(-1).trigger('click')

    expect(wrapper.text()).toContain('CREATE TABLE orders')
    expect(wrapper.text()).toContain('1 个')
    expect(wrapper.emitted('generate')).toBeTruthy()
    expect(wrapper.emitted('save-roots')).toBeTruthy()
    expect(wrapper.emitted('copy')).toBeTruthy()
  })
})
