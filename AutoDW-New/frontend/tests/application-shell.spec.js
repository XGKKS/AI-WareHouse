import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import ApplicationShell from '../src/modules/shell/ApplicationShell.vue'

const mountShell = (activeMenu = 'config') =>
  mount(ApplicationShell, {
    props: { activeMenu },
    slots: { default: '<main class="content">workspace</main>' },
    global: {
      stubs: { 'el-button': { template: '<button><slot /></button>' } },
    },
  })

describe('ApplicationShell', () => {
  it('renders the selected page title and workspace slot', () => {
    const wrapper = mountShell('governance')
    expect(wrapper.find('.header-title').text()).toBe('词根治理')
    expect(wrapper.find('.content').text()).toBe('workspace')
  })

  it('emits the selected menu key and opens settings', async () => {
    const wrapper = mountShell()
    await wrapper.findAll('.nav-item')[2].trigger('click')
    await wrapper.find('.header-actions button').trigger('click')
    expect(wrapper.emitted('select-menu')).toEqual([['batch']])
    expect(wrapper.emitted('open-settings')).toHaveLength(1)
  })
})
