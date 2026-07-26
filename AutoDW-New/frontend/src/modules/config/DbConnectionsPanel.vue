<template>
  <section class="panel db-config-panel">
    <div class="panel-header">
      <div class="card-title"><Coin />数据库连接配置</div>
      <div class="header-actions">
        <el-button type="info" plain @click="$emit('refresh')"><Refresh />刷新</el-button>
        <el-button type="primary" @click="$emit('create')"><Plus />新增连接</el-button>
      </div>
    </div>
    <div class="panel-body">
      <div class="table-wrap">
        <el-table :data="connections" size="small">
          <el-table-column prop="name" label="连接名称" min-width="140" />
          <el-table-column prop="db_type" label="数据库类型" width="140"
            ><template #default="scope"
              ><el-tag>{{ formatDbType(scope.row.db_type) }}</el-tag></template
            ></el-table-column
          >
          <el-table-column prop="host" label="主机" min-width="150" show-overflow-tooltip />
          <el-table-column prop="port" label="端口" width="90" />
          <el-table-column prop="database" label="数据库/服务名" min-width="160" show-overflow-tooltip />
          <el-table-column prop="username" label="用户名" width="120" />
          <el-table-column label="密码" width="90"
            ><template #default="scope"
              ><el-tag :type="scope.row.has_password ? 'success' : 'info'" size="small">{{
                scope.row.has_password ? '已配置' : '未配置'
              }}</el-tag></template
            ></el-table-column
          >
          <el-table-column label="操作" width="240"
            ><template #default="scope"
              ><el-button link :loading="testingId === scope.row.id" @click="$emit('test', scope.row)">测试</el-button
              ><el-button link type="primary" @click="$emit('edit', scope.row)">编辑</el-button
              ><el-button link type="danger" @click="$emit('delete', scope.row)">删除</el-button></template
            ></el-table-column
          >
        </el-table>
      </div>
    </div>
  </section>
</template>

<script setup>
import { Coin, Plus, Refresh } from '@element-plus/icons-vue'

defineProps({
  connections: { type: Array, required: true },
  testingId: { type: String, default: '' },
  formatDbType: { type: Function, required: true },
})
defineEmits(['refresh', 'create', 'test', 'edit', 'delete'])
</script>
