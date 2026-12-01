<template>
  <div class="standards-view workbench-page">
    <section class="panel prompt-workbench-panel">
      <div class="panel-header">
        <div class="card-title"><Operation />规范分段</div>
        <div class="header-actions">
          <el-button type="info" plain :loading="loading" @click="$emit('refresh')"><Refresh />刷新</el-button>
          <el-button type="warning" plain :loading="loading" @click="$emit('reset-all')">全部恢复默认</el-button>
          <el-button type="primary" :loading="saving" @click="$emit('save-all')"><FolderChecked />保存全部</el-button>
        </div>
      </div>
      <div class="panel-body">
        <el-alert
          v-if="migrationNotice"
          class="prompt-segments-alert"
          :title="migrationNotice"
          type="warning"
          :closable="false"
          show-icon
        />
        <div class="segment-grid">
          <button
            v-for="(segment, index) in segments"
            :key="segment.key"
            type="button"
            class="segment-card"
            :class="{ active: selectedSegment?.key === segment.key }"
            @click="$emit('select', segment)"
          >
            <div class="segment-card-title">
              <span class="tag tag-blue">{{ index + 1 }}</span
              ><span>{{ formatTitle(segment.title) }}</span>
            </div>
            <div class="segment-card-stage">{{ segment.stage }}</div>
            <div class="segment-card-note">
              {{ segment.business_description || segment.notes || '点击查看本阶段可干预说明。' }}
            </div>
          </button>
        </div>

        <div class="prompt-common-panel panel sub-panel">
          <div class="panel-header">
            <div class="card-title"><Operation />阶段公共操作</div>
            <div class="header-actions">
              <el-button
                type="warning"
                plain
                :disabled="!selectedSegment"
                :loading="selectedSegment ? resettingMap[selectedSegment.key] : false"
                @click="$emit('reset-one', selectedSegment)"
                >恢复本段默认</el-button
              >
              <el-button
                type="primary"
                :disabled="!selectedSegment"
                :loading="selectedSegment ? savingMap[selectedSegment.key] : false"
                @click="$emit('save-one', selectedSegment)"
                >保存本段</el-button
              >
            </div>
          </div>
        </div>

        <div v-if="selectedSegment" class="layout-2 prompt-editor-layout">
          <div class="panel sub-panel">
            <div class="panel-header">
              <div class="card-title"><InfoFilled />阶段说明</div>
            </div>
            <div class="panel-body">
              <div class="prompt-guidance-stack">
                <div class="hint-box">
                  <strong>当前阶段做什么：</strong
                  >{{ selectedSegment.business_description || '该阶段用于补充模型决策要求。' }}
                </div>
                <div class="hint-box">
                  <strong>系统自动注入：</strong>
                  <div v-if="autoContextDetails.length" class="prompt-auto-context-list">
                    <div v-for="item in autoContextDetails" :key="item.label" class="prompt-auto-context-item">
                      <strong>{{ item.label }}：</strong>
                      <pre class="prompt-auto-context-value">{{ item.value }}</pre>
                    </div>
                  </div>
                  <span v-else>无额外上下文</span>
                </div>
                <div v-if="selectedSegment.notes" class="hint-box">
                  <strong>补充说明：</strong>{{ selectedSegment.notes }}
                </div>
              </div>
            </div>
          </div>
          <div class="panel sub-panel">
            <div class="panel-header">
              <div class="card-title"><ChatLineSquare />本阶段补充要求</div>
            </div>
            <div class="panel-body">
              <el-input
                :model-value="selectedSegment.guidance"
                type="textarea"
                :rows="10"
                :placeholder="selectedSegment.guidance_placeholder || '请输入希望模型在本阶段额外遵守的业务要求。'"
                @update:model-value="$emit('update-guidance', $event)"
              />
              <div class="hint-box prompt-guidance-tip">
                这里适合补充业务优先级、同义词判断、命名偏好或避免误判的规则。系统运行参数、输出格式和占位符会自动注入，无法被误删。
              </div>
            </div>
          </div>
        </div>

        <div class="panel sub-panel">
          <div class="panel-header">
            <div class="card-title"><Monitor />发送预览</div>
          </div>
          <div class="panel-body">
            <div v-if="selectedSegment" class="hint-box">
              当前选中：{{
                formatTitle(selectedSegment.title)
              }}。下面是系统自动组装后的只读预览，便于确认补充要求会插入到什么位置。
            </div>
            <details v-if="selectedSegment" class="prompt-preview-details">
              <summary>查看系统 Prompt 与用户 Prompt 预览</summary>
              <div class="prompt-preview-grid">
                <div class="prompt-preview-card">
                  <div class="prompt-preview-title">System Prompt 预览</div>
                  <pre class="prompt-preview-text">{{ systemPreview }}</pre>
                </div>
                <div class="prompt-preview-card">
                  <div class="prompt-preview-title">User Prompt 预览</div>
                  <pre class="prompt-preview-text">{{ userPreview }}</pre>
                </div>
              </div>
            </details>
            <div v-else class="empty-state"><el-empty description="暂无 Prompt 分段数据，请刷新后再编辑" /></div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ChatLineSquare, FolderChecked, InfoFilled, Monitor, Operation, Refresh } from '@element-plus/icons-vue'

defineProps({
  segments: { type: Array, required: true },
  selectedSegment: { type: Object, default: null },
  loading: Boolean,
  saving: Boolean,
  savingMap: { type: Object, required: true },
  resettingMap: { type: Object, required: true },
  migrationNotice: { type: String, default: '' },
  autoContextDetails: { type: Array, required: true },
  systemPreview: { type: String, default: '' },
  userPreview: { type: String, default: '' },
  formatTitle: { type: Function, required: true },
})
defineEmits(['refresh', 'reset-all', 'save-all', 'select', 'reset-one', 'save-one', 'update-guidance'])
</script>
