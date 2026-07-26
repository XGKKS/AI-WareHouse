import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import HistoryDialogs from '../src/modules/history/HistoryDialogs.vue'

const mountDialogs = () =>
  mount(HistoryDialogs, {
    props: {
      historyViewVisible: true,
      historyTitle: '记录 1 - 订单表',
      historyDdl: 'CREATE TABLE orders (id BIGINT);',
      historyRecord: { id: 1, execute_status: 'success', connection_name: 'local', execute_time: 'now' },
      executeVisible: true,
      executeRecord: { id: 1, db_type: 'mysql' },
      selectedConnectionId: 'connection-1',
      matchedConnections: [{ id: 'connection-1', name: 'local', db_type: 'mysql' }],
      statementCount: 1,
      formatTimestamp: (timestamp) => timestamp,
      formatDbType: (dbType) => dbType,
      highlightSql: (sql) => sql,
    },
    global: {
      stubs: {
        'el-dialog': { template: '<section><slot /><slot name="footer" /></section>' },
        'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
        'el-tag': { template: '<span><slot /></span>' },
        'el-form': { template: '<form><slot /></form>' },
        'el-form-item': { template: '<div><slot /></div>' },
        'el-select': true,
        'el-option': true,
        'el-alert': true,
      },
    },
  })

describe('HistoryDialogs', () => {
  it('shows history SQL and emits copy and history-only execution commands', async () => {
    const wrapper = mountDialogs()
    const buttons = wrapper.findAll('button')

    await buttons[0].trigger('click')
    await buttons[1].trigger('click')
    await buttons.at(-1).trigger('click')

    expect(wrapper.text()).toContain('CREATE TABLE orders')
    expect(wrapper.text()).toContain('已建表')
    expect(wrapper.emitted('copy')).toBeTruthy()
    expect(wrapper.emitted('open-execute')[0]).toEqual([expect.objectContaining({ id: 1 })])
    expect(wrapper.emitted('execute')).toBeTruthy()
  })
})
