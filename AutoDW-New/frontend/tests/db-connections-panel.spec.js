import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import DbConnectionsPanel from '../src/modules/config/DbConnectionsPanel.vue'

describe('DbConnectionsPanel', () => {
  it('emits refresh and create actions from the connection toolbar', async () => {
    const wrapper = mount(DbConnectionsPanel, {
      props: { connections: [], formatDbType: (value) => value },
      global: {
        stubs: {
          'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
          'el-table': true,
          'el-table-column': true,
          'el-tag': true,
        },
      },
    })
    const buttons = wrapper.findAll('button')
    await buttons[0].trigger('click')
    await buttons[1].trigger('click')
    expect(wrapper.emitted('refresh')).toBeTruthy()
    expect(wrapper.emitted('create')).toBeTruthy()
  })
})
