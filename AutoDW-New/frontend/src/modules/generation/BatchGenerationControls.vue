<template>
  <div class="batch-generation-controls">
    <div class="layout-2 generation-layout">
      <section class="panel generation-input-panel">
        <div class="panel-header">
          <div class="card-title"><Lightning />建表生成</div>
        </div>
        <div class="panel-body">
          <div class="config-item generation-mode-row">
            <span class="config-label">输入方式：</span>
            <div class="segment generation-segment">
              <button
                type="button"
                :class="{ active: generationMode === 'text' }"
                :disabled="batchGenerating"
                @click="update('generationMode', 'text')"
              >
                文本输入
              </button>
              <button
                type="button"
                :class="{ active: generationMode === 'excel' }"
                :disabled="batchGenerating"
                @click="update('generationMode', 'excel')"
              >
                Excel上传
              </button>
            </div>
          </div>
          <div v-if="generationMode === 'text'" class="panel sub-panel text-input-card">
            <div class="panel-header">
              <div class="card-title"><Document />建表需求</div>
            </div>
            <div class="panel-body">
              <el-input
                :model-value="description"
                type="textarea"
                :rows="8"
                :disabled="batchGenerating"
                placeholder="请输入自然语言描述，例如：&#10;创建一个订单表，包含订单号、用户ID、金额、下单时间等字段"
                @update:model-value="update('description', $event)"
              />
            </div>
          </div>
          <div v-else class="upload-section generation-upload-section">
            <el-upload
              ref="uploadRef"
              :auto-upload="false"
              :on-change="handleFileChange"
              :limit="1"
              accept=".xlsx"
              :disabled="batchGenerating"
            >
              <el-button type="primary" plain :disabled="batchGenerating"><FolderOpened />选择Excel文件</el-button>
            </el-upload>
            <el-button type="success" :disabled="batchGenerating" @click="$emit('download-template')"
              ><FolderChecked />下载模板</el-button
            >
            <span class="config-hint">{{ batchFileName || '选择 Excel 文件后，可点击“开始生成”按钮' }}</span>
          </div>
        </div>
      </section>
      <section class="panel preview-panel">
        <div class="panel-header">
          <div class="card-title"><Operation />解析预览</div>
        </div>
        <div class="panel-body">
          <div v-if="generationMode === 'excel' && parsedBatchTables.length" class="table-wrap">
            <el-table :data="parsedBatchTables" size="small" max-height="280">
              <el-table-column type="index" label="序号" width="70" :index="(index) => index + 1" />
              <el-table-column prop="layer" label="分层" width="90" />
              <el-table-column prop="subjectDomain" label="主题域" width="110" />
              <el-table-column prop="tableName" label="表名" min-width="180" show-overflow-tooltip />
              <el-table-column prop="fieldCount" label="字段数量" width="100" />
            </el-table>
          </div>
          <el-empty v-else description="Excel 解析后将在这里预览表结构" />
        </div>
      </section>
    </div>
    <section class="panel generation-params-panel">
      <div class="panel-body">
        <div class="config-row generation-config-row">
          <div class="config-item">
            <span class="config-label">数据库类型：</span
            ><el-select
              :model-value="batchDbType"
              style="width: 150px"
              :disabled="batchGenerating"
              @update:model-value="update('batchDbType', $event)"
              ><el-option label="MySQL" value="mysql" /><el-option label="PostgreSQL" value="postgresql" /><el-option
                label="Oracle"
                value="oracle" /><el-option label="达梦" value="dm"
            /></el-select>
          </div>
          <div class="config-item">
            <span class="config-label">词根匹配：</span
            ><el-select
              :model-value="batchRootPriority"
              style="width: 150px"
              :disabled="batchGenerating"
              @update:model-value="update('batchRootPriority', $event)"
              ><el-option label="优先全称" value="full" /><el-option label="优先缩写" value="abbr"
            /></el-select>
          </div>
          <div class="config-item">
            <span class="config-label">分词模式：</span
            ><el-select
              :model-value="batchCutMode"
              style="width: 180px"
              :disabled="batchGenerating"
              @update:model-value="update('batchCutMode', $event)"
              ><el-option label="精准模式" value="accurate" /><el-option label="全模式" value="full" /><el-option
                label="搜索引擎模式"
                value="search"
            /></el-select>
          </div>
          <div class="config-item">
            <span class="config-label">最终校验：</span
            ><el-switch
              :model-value="batchEnableValidation"
              :disabled="batchGenerating"
              active-text="开启"
              inactive-text="关闭"
              @update:model-value="update('batchEnableValidation', $event)"
            /><span class="config-hint">关闭可提高生成速度</span>
          </div>
          <div v-if="generationMode === 'excel'" class="config-item">
            <span class="config-label">并发线程：</span
            ><el-select
              :model-value="batchMaxWorkers"
              style="width: 120px"
              :disabled="batchGenerating"
              @update:model-value="update('batchMaxWorkers', $event)"
              ><el-option v-for="num in 10" :key="num" :label="num + ' 个'" :value="num"
            /></el-select>
          </div>
          <div class="config-item">
            <span class="config-label">大小写：</span
            ><el-segmented
              :model-value="identifierCase"
              :options="identifierCaseOptions"
              :disabled="batchGenerating"
              @update:model-value="update('identifierCase', $event)"
            />
          </div>
        </div>
        <div class="action-row generation-action-row">
          <el-button
            type="success"
            :loading="batchGenerating"
            :disabled="!apiKey || (generationMode === 'excel' ? !hasBatchFile : !description.trim())"
            @click="$emit('start')"
            ><Lightning />{{
              batchGenerating ? '生成中...' : generationMode === 'excel' ? '开始生成' : '开始解析并生成'
            }}</el-button
          >
          <el-button v-if="batchGenerating" type="danger" @click="$emit('cancel')">终止任务</el-button>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Document, FolderChecked, FolderOpened, Lightning, Operation } from '@element-plus/icons-vue'

defineProps({
  generationMode: { type: String, required: true },
  description: { type: String, required: true },
  batchGenerating: Boolean,
  batchFileName: { type: String, default: '' },
  parsedBatchTables: { type: Array, required: true },
  batchDbType: { type: String, required: true },
  batchRootPriority: { type: String, required: true },
  batchCutMode: { type: String, required: true },
  batchEnableValidation: Boolean,
  batchMaxWorkers: { type: Number, required: true },
  identifierCase: { type: String, required: true },
  identifierCaseOptions: { type: Array, required: true },
  apiKey: { type: String, default: '' },
  hasBatchFile: Boolean,
})
const emit = defineEmits([
  'update:generationMode',
  'update:description',
  'update:batchDbType',
  'update:batchRootPriority',
  'update:batchCutMode',
  'update:batchEnableValidation',
  'update:batchMaxWorkers',
  'update:identifierCase',
  'file-change',
  'download-template',
  'start',
  'cancel',
])
const uploadRef = ref(null)
const update = (name, value) => emit(`update:${name}`, value)
const handleFileChange = (file) => {
  uploadRef.value?.clearFiles()
  emit('file-change', file)
}
</script>
