import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BatchGenerationProgress from '../src/modules/generation/BatchGenerationProgress.vue'

describe('BatchGenerationProgress', () => {
  it('renders field progress and statistics supplied by the generation workflow', () => {
    const wrapper = mount(BatchGenerationProgress, {
      props: {
        batchGenerating: true,
        batchProgressPercent: 42,
        generationMilestones: [{ step: 1, title: '解析输入', status: 'completed' }],
        fieldProgress: { phase_label: '字段生成中', completed_items: 4, total_items: 10 },
        fieldProgressAvailable: true,
        fieldProgressPercent: 40,
        fieldStats: { matched_count: 2, unmatched_count: 3, total_fields: 5 },
        fieldStatsAvailable: true,
      },
      global: { stubs: { 'el-progress': true } },
    })

    expect(wrapper.text()).toContain('42%')
    expect(wrapper.text()).toContain('4/10')
    expect(wrapper.text()).toContain('历史词根匹配')
  })
})
