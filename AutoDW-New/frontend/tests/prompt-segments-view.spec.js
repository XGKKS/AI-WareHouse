import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import PromptSegmentsView from '../src/modules/standards/PromptSegmentsView.vue'

const segment = {
  key: 'field-name',
  title: '1. 字段命名',
  stage: 'field_processor.naming',
  guidance: '复用标准词根',
  business_description: '生成字段名称',
}

const mountView = () =>
  mount(PromptSegmentsView, {
    props: {
      segments: [segment],
      selectedSegment: segment,
      savingMap: {},
      resettingMap: {},
      autoContextDetails: [],
      formatTitle: (title) => title,
    },
    global: {
      stubs: {
        'el-button': { template: '<button @click="$emit(\'click\')"><slot /></button>' },
        'el-input': {
          props: ['modelValue'],
          template: '<textarea :value="modelValue" @input="$emit(\'update:modelValue\', $event.target.value)" />',
        },
        'el-empty': true,
        'el-alert': true,
      },
    },
  })

describe('PromptSegmentsView', () => {
  it('emits selection and guidance changes for the parent workflow', async () => {
    const wrapper = mountView()
    await wrapper.find('.segment-card').trigger('click')
    await wrapper.find('textarea').setValue('优先使用订单词根')
    expect(wrapper.emitted('select')).toEqual([[segment]])
    expect(wrapper.emitted('update-guidance')).toEqual([['优先使用订单词根']])
  })
})
