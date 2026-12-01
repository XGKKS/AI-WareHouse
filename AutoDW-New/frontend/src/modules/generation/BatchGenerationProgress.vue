<template>
  <section v-if="batchGenerating || batchResult" class="panel generation-progress-panel">
    <div class="panel-header">
      <div class="card-title"><DataAnalysis />建表进度</div>
    </div>
    <div class="panel-body">
      <div class="progress-card generation-progress-card">
        <div class="progress-header">
          <span class="progress-title">建表进度</span>
          <span class="progress-text">{{ batchProgress || '准备中' }} · {{ batchProgressPercent }}%</span>
        </div>
        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: batchProgressPercent + '%' }" />
        </div>

        <div class="milestone-track">
          <div
            v-for="milestone in generationMilestones"
            :key="milestone.step"
            class="milestone-item"
            :class="{ done: milestone.status === 'completed', active: milestone.status === 'active' }"
          >
            <div class="milestone-step">{{ milestone.status === 'completed' ? '✓' : milestone.step }}</div>
            <div class="milestone-title">{{ milestone.title }}</div>
            <div v-if="milestone.sub_progress" class="milestone-sub">{{ milestone.sub_progress }}</div>
          </div>
        </div>

        <div v-if="fieldProgressAvailable" class="field-progress-section">
          <div class="field-progress-line">
            <span>{{ fieldProgress.phase_label || '字段生成中' }}</span>
            <span v-if="fieldProgress.thread_count !== undefined">线程 {{ fieldProgress.thread_count }}</span>
            <span v-if="fieldProgress.batch_count !== undefined"
              >批次 {{ fieldProgress.completed_batches || 0 }}/{{ fieldProgress.batch_count || 0 }}</span
            >
            <span v-if="fieldProgress.current_batch">当前第 {{ fieldProgress.current_batch }} 批</span>
            <span v-if="fieldProgress.total_items !== undefined">
              {{ fieldProgress.completed_items || 0 }}/{{ fieldProgress.total_items || 0 }}
              {{ fieldProgress.target_item_label || '项' }}
            </span>
          </div>
          <el-progress :percentage="fieldProgressPercent" :show-text="true" stroke-width="6" />
        </div>

        <div v-if="fieldStatsAvailable" class="stat-grid">
          <div class="stat-item">
            <div class="stat-value">{{ fieldStats.matched_count }}</div>
            <div class="stat-label">历史词根匹配</div>
          </div>
          <div class="stat-item">
            <div class="stat-value">{{ fieldStats.unmatched_count }}</div>
            <div class="stat-label">需要 LLM 生成</div>
          </div>
          <div class="stat-item">
            <div class="stat-value">{{ fieldStats.total_fields }}</div>
            <div class="stat-label">去重词根数</div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { DataAnalysis } from '@element-plus/icons-vue'

defineProps({
  batchGenerating: Boolean,
  batchResult: { type: Object, default: null },
  batchProgress: { type: String, default: '' },
  batchProgressPercent: { type: Number, required: true },
  generationMilestones: { type: Array, required: true },
  fieldProgress: { type: Object, default: () => ({}) },
  fieldProgressAvailable: Boolean,
  fieldProgressPercent: { type: Number, required: true },
  fieldStats: { type: Object, default: () => ({}) },
  fieldStatsAvailable: Boolean,
})
</script>
