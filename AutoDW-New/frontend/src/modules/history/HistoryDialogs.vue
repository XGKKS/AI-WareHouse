<template>
  <el-dialog
    :model-value="historyViewVisible"
    :title="historyTitle"
    width="800px"
    @update:model-value="$emit('update:historyViewVisible', $event)"
  >
    <div class="sql-container-header">
      <el-button type="success" size="small" @click="$emit('copy')">📋 复制全部</el-button>
      <el-button type="primary" size="small" :disabled="!historyRecord" @click="$emit('open-execute', historyRecord)">
        建表
      </el-button>
    </div>
    <div v-if="historyRecord?.execute_status" class="history-execute-summary">
      <el-tag :type="historyRecord.execute_status === 'success' ? 'success' : 'danger'" size="small">
        {{ historyRecord.execute_status === 'success' ? '已建表' : '执行失败' }}
      </el-tag>
      <span>连接：{{ historyRecord.connection_name || '-' }}</span>
      <span>时间：{{ formatTimestamp(historyRecord.execute_time) }}</span>
      <span v-if="historyRecord.executed_count">语句：{{ historyRecord.executed_count }} 条</span>
      <span v-if="historyRecord.execute_message">结果：{{ historyRecord.execute_message }}</span>
    </div>
    <div class="sql-container">
      <!-- Parent-owned formatter preserves the existing SQL highlight behavior. -->
      <!-- eslint-disable-next-line vue/no-v-html -->
      <pre class="sql-output" v-html="highlightSql(historyDdl)" />
    </div>
    <template #footer>
      <el-button @click="$emit('update:historyViewVisible', false)">关闭</el-button>
    </template>
  </el-dialog>

  <el-dialog
    :model-value="executeVisible"
    title="历史SQL一键建表"
    width="620px"
    @update:model-value="$emit('update:executeVisible', $event)"
  >
    <el-form label-width="120px">
      <el-form-item label="脚本类型"
        ><el-tag>{{ formatDbType(executeRecord?.db_type) }}</el-tag></el-form-item
      >
      <el-form-item label="建表语句数"
        ><span>{{ statementCount }}</span></el-form-item
      >
      <el-form-item label="目标连接">
        <el-select
          :model-value="selectedConnectionId"
          placeholder="请选择数据库连接"
          style="width: 360px"
          @update:model-value="$emit('update:selectedConnectionId', $event)"
        >
          <el-option
            v-for="connection in matchedConnections"
            :key="connection.id"
            :label="`${connection.name} (${formatDbType(connection.db_type)})`"
            :value="connection.id"
          />
        </el-select>
      </el-form-item>
      <el-alert
        v-if="matchedConnections.length === 0"
        title="没有匹配的数据库连接，请先到基础配置添加同类型连接。"
        type="warning"
        show-icon
        :closable="false"
      />
    </el-form>
    <template #footer>
      <el-button @click="$emit('update:executeVisible', false)">取消</el-button>
      <el-button type="primary" :loading="executing" :disabled="!selectedConnectionId" @click="$emit('execute')">
        确认建表
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
defineProps({
  historyViewVisible: Boolean,
  historyTitle: { type: String, default: '' },
  historyDdl: { type: String, default: '' },
  historyRecord: { type: Object, default: null },
  executeVisible: Boolean,
  executeRecord: { type: Object, default: null },
  selectedConnectionId: { type: [String, Number], default: '' },
  matchedConnections: { type: Array, required: true },
  statementCount: { type: Number, default: 0 },
  executing: Boolean,
  formatTimestamp: { type: Function, required: true },
  formatDbType: { type: Function, required: true },
  highlightSql: { type: Function, required: true },
})

defineEmits([
  'update:historyViewVisible',
  'update:executeVisible',
  'update:selectedConnectionId',
  'copy',
  'open-execute',
  'execute',
])
</script>
