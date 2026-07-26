<!-- eslint-disable vue/no-mutating-props -- Incremental extraction retains parent-owned reactive form state. -->
<template>
  <div class="config-split redesigned-config">
    <section class="panel">
      <div class="panel-header">
        <div class="card-title"><Service />LLM 配置（推荐qwen 系列）</div>
        <div class="header-actions">
          <el-button type="warning" :disabled="!selectedConfig" @click="$emit('set-default')"
            ><Star />设为默认</el-button
          >
          <el-button type="primary" @click="$emit('save-config')"><FolderChecked />保存配置</el-button>
          <el-button @click="$emit('save-as')"><Plus />另存为</el-button>
          <el-button type="danger" :disabled="!selectedConfig" @click="$emit('delete-config')"
            ><Delete />删除</el-button
          >
        </div>
      </div>
      <div class="panel-body">
        <div class="config-selector">
          <el-select
            :model-value="selectedConfig"
            placeholder="选择配置"
            style="width: 240px"
            @update:model-value="$emit('update:selectedConfig', $event)"
          >
            <el-option
              v-for="item in savedConfigs"
              :key="item.name"
              :label="item.name + (item.isDefault ? ' ★' : '')"
              :value="item.name"
            />
          </el-select>
        </div>
        <div class="form-grid">
          <div class="field">
            <label>API Key</label>
            <div v-if="!apiKeySaved" class="api-key-input">
              <el-input v-model="config.apiKey" type="password" placeholder="请输入 API Key" />
            </div>
            <div v-else class="api-key-saved api-key-display" @click="$emit('reset-api-key')">
              <span class="key-placeholder">API Key 已设置</span>
            </div>
          </div>
          <div class="field"><label>Model</label><el-input v-model="config.model" placeholder="请输入模型名称" /></div>
          <div class="field full">
            <label>API URL</label><el-input v-model="config.apiUrl" placeholder="请输入 API URL" />
          </div>
          <div class="field full">
            <label>Temperature</label>
            <div class="slider-wrap">
              <el-slider v-model="config.temperature" :min="0" :max="1" :step="0.1" /><el-input-number
                v-model="config.temperature"
                :min="0"
                :max="1"
                :step="0.1"
                :precision="1"
                controls-position="right"
              />
            </div>
          </div>
          <div class="field full">
            <div class="hint-box">控制输出随机性：0=确定性输出，1=创意输出。推荐值：0.3（DDL生成）。</div>
          </div>
          <div class="field full">
            <el-button type="primary" :loading="testing" @click="$emit('test')"><Connection />测试连接</el-button>
          </div>
        </div>
      </div>
    </section>
    <section class="panel">
      <div class="panel-header">
        <div class="card-title"><FolderOpened />项目配置</div>
        <div class="header-actions">
          <el-button type="primary" @click="$emit('save-project')"><FolderChecked />保存项目配置</el-button>
        </div>
      </div>
      <div class="panel-body">
        <div class="form-grid">
          <div class="field full">
            <label>行业背景</label
            ><el-input
              v-model="config.industryContext"
              type="textarea"
              :rows="4"
              placeholder="请输入当前项目所属行业背景，例如：保险、零售、电商、制造、医疗等，并补充核心业务术语或场景。"
            />
          </div>
          <div class="field">
            <label>提交人</label
            ><el-input
              :model-value="operatorName"
              maxlength="40"
              show-word-limit
              placeholder="用于共享历史记录中区分任务提交人"
              @update:model-value="$emit('update:operatorName', $event)"
            />
          </div>
          <div class="field full">
            <label>缩写最大字母数</label>
            <div class="slider-wrap">
              <el-slider
                v-model="config.abbrMaxLen"
                :min="abbrMaxLenMin"
                :max="abbrMaxLenMax"
                :step="1"
              /><el-input-number
                v-model="config.abbrMaxLen"
                :min="abbrMaxLenMin"
                :max="abbrMaxLenMax"
                :step="1"
                controls-position="right"
              />
            </div>
          </div>
          <div class="field full">
            <div class="hint-box">
              仅在“优先缩写”模式生效，取值范围 4-10，默认 4。单表生成、批量生成、校验都会使用这个上限。
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
<script setup>
import { Connection, Delete, FolderChecked, FolderOpened, Plus, Service, Star } from '@element-plus/icons-vue'
defineProps({
  config: { type: Object, required: true },
  selectedConfig: { type: String, default: '' },
  savedConfigs: { type: Array, required: true },
  apiKeySaved: Boolean,
  testing: Boolean,
  operatorName: { type: String, default: '' },
  abbrMaxLenMin: { type: Number, required: true },
  abbrMaxLenMax: { type: Number, required: true },
})
defineEmits([
  'set-default',
  'save-config',
  'save-as',
  'delete-config',
  'update:selectedConfig',
  'reset-api-key',
  'test',
  'save-project',
  'update:operatorName',
])
</script>
