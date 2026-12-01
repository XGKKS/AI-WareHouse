<template>
  <div v-if="batchResult || batchNewRoots.length > 0" class="layout-2 generation-output-layout">
    <section v-if="batchResult" class="panel result-card generation-result-panel">
      <div class="panel-header">
        <div class="card-title"><Document />生成结果</div>
        <div class="header-actions">
          <el-button type="primary" plain size="small" @click="$emit('copy')">复制全部SQL</el-button>
          <el-button type="success" plain size="small" @click="$emit('download')">下载SQL文件</el-button>
        </div>
      </div>
      <div class="panel-body">
        <div class="batch-result-stats">
          <el-tag type="success" size="small">成功: {{ batchResult.success_count }}</el-tag>
          <el-tag v-if="batchResult.error_count > 0" type="danger" size="small"
            >失败: {{ batchResult.error_count }}</el-tag
          >
          <el-tag type="info" size="small">耗时: {{ batchResult.elapsed_time_str || '--' }}</el-tag>
          <el-tag v-if="batchResult.validation_info?.corrected" type="success" size="small">已自动修正</el-tag>
        </div>

        <div v-if="batchResult.errors && batchResult.errors.length > 0" class="batch-errors">
          <div class="error-title">错误信息：</div>
          <div v-for="(error, index) in batchResult.errors" :key="index" class="error-item">{{ error }}</div>
        </div>

        <div v-if="batchResult.validation_info?.violations?.length > 0" class="violations-section">
          <div class="section-header">
            <span>违规详情</span>
            <el-button type="text" size="small" @click="$emit('toggle-violations')">
              {{ showViolations ? '收起' : '展开' }}
            </el-button>
          </div>
          <div v-if="showViolations" class="violations-list">
            <div
              v-for="(violation, index) in batchResult.validation_info.violations"
              :key="index"
              class="violation-item"
              :class="violation.level === 'error' ? 'error' : 'warning'"
            >
              <span class="violation-message">{{ violation.message }}</span>
            </div>
          </div>
        </div>

        <div class="sql-container">
          <!-- highlightSql is the existing parent-owned SQL formatter. -->
          <!-- eslint-disable-next-line vue/no-v-html -->
          <pre class="sql-output" v-html="highlightSql(batchResult.full_ddl)" />
        </div>
      </div>
    </section>

    <section class="panel new-roots-card generation-new-roots">
      <div class="panel-header">
        <div class="card-title"><TrendCharts />发现新词根</div>
        <div class="header-actions">
          <el-input
            :model-value="batchNewRootSearchQuery"
            placeholder="搜索新词根（中文或英文）"
            size="small"
            clearable
            class="governance-search"
            @update:model-value="$emit('update:batchNewRootSearchQuery', $event)"
          />
          <el-tag type="warning" size="small">{{ batchNewRoots.length }} 个</el-tag>
          <el-button type="success" size="small" :disabled="batchNewRoots.length === 0" @click="$emit('save-roots')">
            <FolderChecked />保存到历史词根
          </el-button>
        </div>
      </div>
      <div class="panel-body">
        <div v-if="batchNewRoots.length > 0" class="table-wrap">
          <el-table :data="filteredBatchNewRoots" size="small" max-height="360">
            <el-table-column prop="chinese_name" label="中文名" width="120" />
            <el-table-column prop="full_root" label="词根全称" width="150" />
            <el-table-column prop="abbr_root" label="缩写" width="100" />
            <el-table-column prop="recommended_type" label="推荐类型" width="120" />
            <el-table-column prop="business_domain" label="业务域" min-width="120" />
          </el-table>
        </div>
        <el-empty v-else description="暂无新词根，生成 DDL 后将自动显示" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { Document, FolderChecked, TrendCharts } from '@element-plus/icons-vue'

defineProps({
  batchResult: { type: Object, default: null },
  batchNewRoots: { type: Array, required: true },
  filteredBatchNewRoots: { type: Array, required: true },
  showViolations: Boolean,
  batchNewRootSearchQuery: { type: String, default: '' },
  highlightSql: { type: Function, required: true },
})

defineEmits(['copy', 'download', 'toggle-violations', 'update:batchNewRootSearchQuery', 'save-roots'])
</script>
