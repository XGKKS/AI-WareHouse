<template>
  <el-dialog
    :model-value="saveVisible"
    title="💾 LLM 配置另存为"
    width="450px"
    @update:model-value="emit('update:saveVisible', $event)"
  >
    <el-form :model="saveForm" label-width="100px">
      <el-form-item label="配置名称">
        <el-input v-model="saveForm.name" placeholder="请输入配置名称" size="large" />
      </el-form-item>
      <el-form-item label="设为默认">
        <el-switch v-model="saveForm.isDefault" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:saveVisible', false)">取消</el-button>
      <el-button type="primary" @click="emit('save-llm')">保存</el-button>
    </template>
  </el-dialog>

  <el-dialog
    :model-value="connectionVisible"
    title="数据库连接配置"
    width="720px"
    @update:model-value="emit('update:connectionVisible', $event)"
  >
    <el-form :model="connectionForm" label-width="120px">
      <el-form-item label="连接名称"
        ><el-input v-model="connectionForm.name" placeholder="请输入连接名称"
      /></el-form-item>
      <el-form-item label="数据库类型">
        <el-select v-model="connectionForm.db_type" style="width: 220px">
          <el-option label="MySQL" value="mysql" />
          <el-option label="PostgreSQL" value="postgresql" />
          <el-option label="Oracle" value="oracle" />
          <el-option label="达梦" value="dm" />
        </el-select>
      </el-form-item>
      <el-form-item label="主机"
        ><el-input v-model="connectionForm.host" placeholder="数据库服务器地址"
      /></el-form-item>
      <el-form-item label="端口"
        ><el-input-number v-model="connectionForm.port" :min="1" :max="65535" controls-position="right"
      /></el-form-item>
      <el-form-item label="数据库/服务名"
        ><el-input v-model="connectionForm.database" placeholder="MySQL/PG数据库名，Oracle/达梦服务名或实例名"
      /></el-form-item>
      <el-form-item label="用户名"><el-input v-model="connectionForm.username" /></el-form-item>
      <el-form-item label="密码"
        ><el-input v-model="connectionForm.password" type="password" show-password placeholder="编辑时留空表示不修改"
      /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:connectionVisible', false)">取消</el-button>
      <el-button type="primary" @click="emit('save-connection')">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
defineProps({
  saveVisible: Boolean,
  saveForm: { type: Object, required: true },
  connectionVisible: Boolean,
  connectionForm: { type: Object, required: true },
})

const emit = defineEmits(['update:saveVisible', 'update:connectionVisible', 'save-llm', 'save-connection'])
</script>
