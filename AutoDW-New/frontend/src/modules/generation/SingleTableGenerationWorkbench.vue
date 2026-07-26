<template>
  <div class="ddl-view">
    <el-card class="config-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="card-title">⚙️ 建表配置</span>
          <div class="timer-display">
            <el-tag :type="generating ? 'warning' : generateDuration > 0 ? 'success' : 'info'" size="small">
              <span v-if="generating">⏱️ 生成中: {{ formatDuration(currentDuration) }}</span>
              <span v-else-if="generateDuration > 0">✅ 耗时: {{ formatDuration(generateDuration) }}</span>
              <span v-else>⏳ 准备就绪</span>
            </el-tag>
          </div>
        </div>
      </template>
      <div class="ddl-config-row">
        <div class="config-item">
          <span class="config-label">词根匹配优先级：</span>
          <el-select
            :model-value="rootMatchPriority"
            style="width: 180px"
            @update:model-value="$emit('update:rootMatchPriority', $event)"
          >
            <el-option label="🌟 优先词根全称" value="full" />
            <el-option label="🔤 优先缩写词根" value="abbr" />
          </el-select>
        </div>
        <div class="config-item">
          <span class="config-label">数据库类型：</span>
          <el-select :model-value="dbType" style="width: 150px" @update:model-value="$emit('update:dbType', $event)">
            <el-option label="🐬 MySQL" value="mysql" />
            <el-option label="🐘 PostgreSQL" value="postgresql" />
            <el-option label="🔶 Oracle" value="oracle" />
            <el-option label="🔷 达梦" value="dm" />
          </el-select>
        </div>
        <div class="config-item">
          <span class="config-label">最终校验：</span>
          <el-switch
            :model-value="enableValidation"
            active-text="开启"
            inactive-text="关闭"
            @update:model-value="$emit('update:enableValidation', $event)"
          />
          <span class="config-hint">（关闭可提高生成速度）</span>
        </div>
      </div>
    </el-card>

    <div class="ddl-input-section">
      <el-card class="input-card requirement-card" shadow="hover">
        <template #header>
          <div class="card-header"><span class="card-title">📋 建表需求</span></div>
        </template>
        <el-input
          :model-value="description"
          type="textarea"
          :rows="8"
          placeholder="请输入自然语言描述，例如：
创建一个订单表，包含订单号、用户ID、金额、下单时间等字段"
          @update:model-value="$emit('update:description', $event)"
        />
        <div class="generate-action">
          <el-button type="success" size="large" :loading="generating" class="generate-btn" @click="$emit('generate')">
            <span v-if="!generating">✨</span>
            {{ generating ? '生成中...' : '生成 DDL' }}
          </el-button>
        </div>
      </el-card>

      <el-card class="new-roots-card" shadow="hover">
        <div class="new-roots-header">
          <span class="new-roots-title">🌱 发现新词根</span>
          <el-tag type="warning" size="small">{{ newRoots.length }} 个</el-tag>
          <el-button
            type="success"
            size="small"
            class="save-roots-btn"
            :disabled="newRoots.length === 0"
            @click="$emit('save-roots')"
          >
            💾 保存到历史词根
          </el-button>
        </div>
        <div class="new-roots-list">
          <el-table v-if="newRoots.length > 0" :data="newRoots" size="small" max-height="300" stripe>
            <el-table-column prop="chinese_name" label="中文名" width="120" />
            <el-table-column prop="full_root" label="词根全称" width="150" />
            <el-table-column prop="abbr_root" label="缩写" width="100" />
            <el-table-column prop="recommended_type" label="推荐类型" width="120" />
            <el-table-column prop="business_domain" label="业务域" />
          </el-table>
          <el-empty v-else description="暂无新词根，生成 DDL 后将自动显示" />
        </div>
      </el-card>
    </div>

    <el-card class="result-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="card-title">🎯 生成的 DDL</span>
          <el-button v-if="generatedSql" type="primary" plain size="small" @click="$emit('copy')">复制 SQL</el-button>
        </div>
      </template>
      <div v-if="generatedSql" class="sql-container">
        <!-- Parent-owned formatter preserves the existing SQL highlight behavior. -->
        <!-- eslint-disable-next-line vue/no-v-html -->
        <pre class="sql-output" v-html="highlightSql(generatedSql)" />
      </div>
      <el-empty v-else description="点击上方「生成 DDL」按钮生成建表语句" />
    </el-card>
  </div>
</template>

<script setup>
defineProps({
  rootMatchPriority: { type: String, required: true },
  dbType: { type: String, required: true },
  enableValidation: Boolean,
  description: { type: String, default: '' },
  generatedSql: { type: String, default: '' },
  generating: Boolean,
  generateDuration: { type: Number, default: 0 },
  currentDuration: { type: Number, default: 0 },
  newRoots: { type: Array, required: true },
  formatDuration: { type: Function, required: true },
  highlightSql: { type: Function, required: true },
})

defineEmits([
  'update:rootMatchPriority',
  'update:dbType',
  'update:enableValidation',
  'update:description',
  'generate',
  'save-roots',
  'copy',
])
</script>
