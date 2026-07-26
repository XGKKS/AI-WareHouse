<template>
  <div class="history-view">
    <el-card class="config-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="card-title">📜 建表历史记录</span>
          <div class="header-actions">
            <el-button type="info" plain size="small" @click="$emit('refresh')">🔄 刷新</el-button>
            <el-button v-if="historyList.length" type="danger" plain size="small" @click="$emit('clear')"
              >🗑️ 清空全部</el-button
            >
          </div>
        </div>
      </template>
      <div v-if="loading" class="loading-container"><el-loading text="加载中..." /></div>
      <div v-else-if="!historyList.length" class="empty-history"><el-empty description="暂无建表记录" /></div>
      <div v-else class="history-list table-wrap">
        <el-table :data="historyList" size="small" stripe height="100%" class="history-table" :fit="false">
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="type" label="类型" width="80"
            ><template #default="{ row }"
              ><el-tag :type="row.type === 'batch' ? 'success' : 'primary'">{{
                row.type === 'batch' ? '批量' : '单一'
              }}</el-tag></template
            ></el-table-column
          >
          <el-table-column label="描述" min-width="260" show-overflow-tooltip
            ><template #default="{ row }">{{ formatDescription(row.description) }}</template></el-table-column
          >
          <el-table-column prop="tables_count" label="表数量" width="78" />
          <el-table-column prop="success_count" label="成功数" width="78" />
          <el-table-column label="提交人" width="110" show-overflow-tooltip
            ><template #default="{ row }">{{ row.operator_name || '-' }}</template></el-table-column
          >
          <el-table-column prop="db_type" label="数据库类型" width="112"
            ><template #default="{ row }"
              ><el-tag :type="row.db_type ? 'info' : ''">{{ formatDbType(row.db_type) }}</el-tag></template
            ></el-table-column
          >
          <el-table-column prop="root_match_priority" label="词根匹配" width="96"
            ><template #default="{ row }"
              ><el-tag :type="row.root_match_priority ? 'warning' : ''">{{
                formatRootPriority(row.root_match_priority)
              }}</el-tag></template
            ></el-table-column
          >
          <el-table-column prop="timestamp" label="时间" width="180"
            ><template #default="{ row }">{{ formatTimestamp(row.timestamp) }}</template></el-table-column
          >
          <el-table-column label="建表记录" width="170" show-overflow-tooltip
            ><template #default="{ row }"
              ><div v-if="row.execute_status" class="execute-record-cell">
                <el-tag :type="row.execute_status === 'success' ? 'success' : 'danger'" size="small">{{
                  row.execute_status === 'success' ? '已建表' : '执行失败'
                }}</el-tag
                ><span class="execute-record-text">{{ row.connection_name || '-' }}</span>
              </div>
              <span v-else class="execute-record-empty">未执行</span></template
            ></el-table-column
          >
          <el-table-column label="操作" width="140"
            ><template #default="{ row }"
              ><el-button size="small" link @click="$emit('view', row)">查看</el-button
              ><el-button size="small" link type="success" @click="$emit('download', row.id)">下载</el-button
              ><el-button size="small" link type="danger" @click="$emit('delete', row.id)">删除</el-button></template
            ></el-table-column
          >
          <el-table-column label="一键建表" width="96" fixed="right"
            ><template #default="{ row }"
              ><el-button size="small" type="primary" @click="$emit('execute', row)">建表</el-button></template
            ></el-table-column
          >
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup>
defineProps({
  historyList: { type: Array, required: true },
  loading: Boolean,
  formatDescription: { type: Function, required: true },
  formatDbType: { type: Function, required: true },
  formatRootPriority: { type: Function, required: true },
  formatTimestamp: { type: Function, required: true },
})
defineEmits(['refresh', 'clear', 'view', 'download', 'delete', 'execute'])
</script>
