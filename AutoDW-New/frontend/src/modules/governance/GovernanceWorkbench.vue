<template>
  <div class="governance-view workbench-page">
    <section class="panel governance-main-panel">
      <div class="panel-header">
        <div class="card-title governance-title"><FolderChecked />标准词根治理</div>
        <div class="header-actions">
          <el-button type="primary" size="small" :loading="governanceRunning" @click="$emit('run')">发起治理</el-button>
          <el-button type="success" size="small" :disabled="governanceCandidates.length === 0" @click="$emit('apply')"
            >应用结果</el-button
          >
          <el-button type="info" plain size="small" @click="$emit('refresh')">刷新</el-button>
        </div>
      </div>
      <div class="panel-body">
        <div class="progress-card governance-progress-card">
          <div class="progress-header">
            <span class="progress-title">治理进度</span>
            <el-tag :type="governanceRunning ? 'warning' : 'success'">{{ governanceStatusText || '未开始' }}</el-tag>
          </div>
          <div class="config-row governance-progress-meta">
            <span>原始词根：{{ governanceStats.rawCount }}</span>
            <span>整理后：{{ governanceStats.preparedCount }}</span>
            <span>剔除标准：{{ governanceStats.excludedStandardCount }}</span>
            <span>待治理：{{ governanceStats.filteredCount }}</span>
            <span>候选结果：{{ governanceStats.candidateCount }}</span>
            <span>已耗时：{{ governanceElapsedText }}</span>
          </div>
          <div v-if="governanceStats.chunkCount > 0" class="config-row governance-progress-meta">
            <span>总批次：{{ governanceStats.chunkCount }}</span>
            <span>并发线程：{{ governanceStats.actualWorkers || governanceStats.requestedWorkers }}</span>
            <span>已完成：{{ governanceStats.completedChunks }}/{{ governanceStats.chunkCount }}</span>
            <span v-if="governanceStats.activeChunksText">处理中：{{ governanceStats.activeChunksText }}</span>
          </div>
          <div class="governance-progress-detail">
            {{
              governanceDetailText ||
              '等待发起治理，系统将依次加载历史词根、清洗去重、构建提示词、请求模型并生成候选标准词根。'
            }}
          </div>
          <div class="milestone-track governance-milestone-track">
            <div
              v-for="(title, index) in governanceMilestoneTitles"
              :key="title"
              class="milestone-item"
              :class="{ done: index < governanceActiveStep, active: index === governanceActiveStep }"
            >
              <div class="milestone-step">{{ index + 1 }}</div>
              <div class="milestone-title">{{ title }}</div>
            </div>
          </div>
        </div>

        <div class="gov-stats">
          <el-tag type="success">标准词根: {{ standardRoots.length }} 条</el-tag>
          <el-tag type="primary">治理来源: {{ historicalRoots.length }} 条</el-tag>
        </div>

        <div class="governance-panels">
          <div class="governance-panel-column">
            <div class="toolbar">
              <div class="card-title">历史词根</div>
              <div class="header-actions">
                <el-button
                  type="primary"
                  plain
                  size="small"
                  :disabled="historicalRoots.length === 0"
                  @click="$emit('save-historical')"
                  >保存</el-button
                >
                <el-button type="info" plain size="small" @click="$emit('refresh')">刷新</el-button>
                <el-button type="warning" plain size="small" @click="$emit('add-root', 'historical')"
                  >手动添加</el-button
                >
                <el-button
                  type="danger"
                  plain
                  size="small"
                  :disabled="historicalRoots.length === 0"
                  @click="$emit('clear-historical')"
                  >清除全部</el-button
                >
              </div>
            </div>
            <div class="table-wrap governance-table-wrap">
              <el-table
                :data="filteredHistoricalRoots"
                size="small"
                height="320"
                stripe
                empty-text="暂无历史词根，生成DDL后会自动记录"
              >
                <el-table-column prop="business_domain" label="业务域" width="90" />
                <el-table-column prop="domain_code" label="域编码" width="70" />
                <el-table-column prop="chinese_name" label="中文名称" width="100" />
                <el-table-column prop="full_root" label="全称词根" width="115" />
                <el-table-column prop="abbr_root" label="缩写词根" width="90" />
                <el-table-column prop="recommended_type" label="推荐类型" width="96" />
                <el-table-column label="操作" width="76">
                  <template #default="{ row }">
                    <el-button type="primary" link size="small" @click="$emit('edit-historical', row)">编辑</el-button>
                    <el-button type="danger" link size="small" @click="$emit('remove-historical', row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>
          <div class="governance-panel-column">
            <div class="toolbar"><div class="card-title">治理结果</div></div>
            <div class="table-wrap governance-table-wrap">
              <el-table
                :data="governanceCandidates"
                size="small"
                height="320"
                stripe
                empty-text="点击“发起治理”后，这里会展示待应用的标准词根候选"
              >
                <el-table-column prop="business_domain" label="业务域" width="90" />
                <el-table-column prop="domain_code" label="域编码" width="70" />
                <el-table-column prop="chinese_name" label="中文名称" width="100" />
                <el-table-column prop="full_root" label="全称词根" width="115" />
                <el-table-column prop="abbr_root" label="缩写词根" width="90" />
                <el-table-column prop="recommended_type" label="推荐类型" width="96" />
                <el-table-column prop="governance_status" label="治理状态" width="88" />
              </el-table>
            </div>
          </div>
        </div>

        <div class="toolbar standard-roots-toolbar">
          <div class="card-title">当前标准词根</div>
          <div class="header-actions">
            <el-input
              :model-value="standardRootSearchQuery"
              placeholder="搜索标准词根（中文或英文）"
              size="small"
              clearable
              class="governance-search"
              @update:model-value="$emit('update:standardRootSearchQuery', $event)"
            />
            <el-button type="info" plain size="small" @click="$emit('refresh')">刷新</el-button>
            <el-button type="warning" plain size="small" @click="$emit('add-root', 'standard')">手动添加</el-button>
            <el-upload
              ref="standardRootsUpload"
              :auto-upload="false"
              :show-file-list="false"
              :limit="1"
              accept=".xlsx,.csv,.txt"
              @change="handleStandardImport"
            >
              <el-button type="primary" plain size="small">Excel导入</el-button>
            </el-upload>
            <el-button
              type="success"
              plain
              size="small"
              :disabled="standardRoots.length === 0"
              @click="$emit('export-standard')"
              >导出Excel</el-button
            >
          </div>
        </div>
        <div class="table-wrap governance-standard-table">
          <el-table :data="filteredStandardRoots" size="small" max-height="320" stripe :fit="false">
            <el-table-column prop="business_domain" label="业务域" width="100" />
            <el-table-column prop="domain_code" label="域编码" width="80" />
            <el-table-column prop="chinese_name" label="中文名称" width="120" />
            <el-table-column prop="full_root" label="全称词根" width="150" />
            <el-table-column prop="abbr_root" label="缩写词根" width="100" />
            <el-table-column prop="recommended_type" label="推荐类型" width="120" />
            <el-table-column prop="updated_at" label="最近修改" width="170" />
            <el-table-column label="操作" width="160">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="$emit('edit-standard', row)">编辑</el-button>
                <el-button type="danger" link size="small" @click="$emit('remove-standard', row)">删除</el-button>
                <el-button type="info" link size="small" @click="$emit('show-history', row)">记录</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { FolderChecked } from '@element-plus/icons-vue'

defineProps({
  governanceRunning: Boolean,
  governanceCandidates: { type: Array, required: true },
  governanceStatusText: { type: String, default: '' },
  governanceStats: { type: Object, required: true },
  governanceElapsedText: { type: String, required: true },
  governanceDetailText: { type: String, default: '' },
  governanceMilestoneTitles: { type: Array, required: true },
  governanceActiveStep: { type: Number, required: true },
  standardRoots: { type: Array, required: true },
  historicalRoots: { type: Array, required: true },
  filteredHistoricalRoots: { type: Array, required: true },
  standardRootSearchQuery: { type: String, default: '' },
  filteredStandardRoots: { type: Array, required: true },
})

const emit = defineEmits([
  'run',
  'apply',
  'refresh',
  'save-historical',
  'add-root',
  'clear-historical',
  'edit-historical',
  'remove-historical',
  'update:standardRootSearchQuery',
  'import-standard',
  'export-standard',
  'edit-standard',
  'remove-standard',
  'show-history',
])

const standardRootsUpload = ref(null)
const handleStandardImport = (file) => {
  standardRootsUpload.value?.clearFiles()
  emit('import-standard', file)
}
</script>
