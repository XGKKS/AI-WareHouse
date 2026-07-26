<template>
  <el-dialog
    :model-value="historicalEditVisible"
    title="编辑词根"
    width="500px"
    @update:model-value="emit('update:historicalEditVisible', $event)"
  >
    <RootForm :model="historicalRoot" />
    <template #footer
      ><el-button @click="emit('update:historicalEditVisible', false)">取消</el-button
      ><el-button type="primary" @click="emit('save-historical')">确定</el-button></template
    >
  </el-dialog>
  <el-dialog
    :model-value="standardEditVisible"
    title="编辑标准词根"
    width="520px"
    @update:model-value="emit('update:standardEditVisible', $event)"
  >
    <RootForm :model="standardRoot" />
    <template #footer
      ><el-button @click="emit('update:standardEditVisible', false)">取消</el-button
      ><el-button type="primary" @click="emit('save-standard')">确定</el-button></template
    >
  </el-dialog>
  <el-dialog
    :model-value="historyVisible"
    :title="historyTitle"
    width="760px"
    @update:model-value="emit('update:historyVisible', $event)"
  >
    <el-table :data="history" size="small" max-height="420" stripe>
      <el-table-column prop="edited_at" label="修改时间" width="180" />
      <el-table-column prop="action" label="动作" width="90" />
      <el-table-column label="修改前" min-width="220"
        ><template #default="{ row }"
          ><div>{{ formatSnapshot(row.before) }}</div></template
        ></el-table-column
      >
      <el-table-column label="修改后" min-width="220"
        ><template #default="{ row }"
          ><div>{{ formatSnapshot(row.after) }}</div></template
        ></el-table-column
      >
    </el-table>
    <template #footer><el-button @click="emit('update:historyVisible', false)">关闭</el-button></template>
  </el-dialog>
  <el-dialog
    :model-value="addVisible"
    title="➕ 添加词根"
    width="500px"
    @update:model-value="emit('update:addVisible', $event)"
  >
    <el-form :model="addForm" label-width="100px">
      <el-form-item label="业务域"
        ><el-input v-model="addForm.businessDomain" placeholder="如：订单" size="large"
      /></el-form-item>
      <el-form-item label="域编码"
        ><el-input v-model="addForm.domainCode" placeholder="如：ord" size="large"
      /></el-form-item>
      <el-form-item label="中文名称"
        ><el-input v-model="addForm.chineseName" placeholder="如：订单号" size="large"
      /></el-form-item>
      <el-form-item label="词根全称"
        ><el-input v-model="addForm.fullRoot" placeholder="如：order_no" size="large"
      /></el-form-item>
      <el-form-item label="缩写词根"
        ><el-input v-model="addForm.abbrRoot" placeholder="如：ord_no" size="large"
      /></el-form-item>
      <el-form-item label="推荐类型"
        ><el-input v-model="addForm.recommendedType" placeholder="如：VARCHAR(64)" size="large"
      /></el-form-item>
    </el-form>
    <template #footer
      ><el-button @click="emit('update:addVisible', false)">取消</el-button
      ><el-button type="primary" @click="emit('add-root')">添加</el-button></template
    >
  </el-dialog>
</template>

<script setup>
import RootForm from './RootForm.vue'

defineProps({
  historicalEditVisible: Boolean,
  historicalRoot: { type: Object, required: true },
  standardEditVisible: Boolean,
  standardRoot: { type: Object, required: true },
  historyVisible: Boolean,
  historyTitle: { type: String, required: true },
  history: { type: Array, required: true },
  formatSnapshot: { type: Function, required: true },
  addVisible: Boolean,
  addForm: { type: Object, required: true },
})

const emit = defineEmits([
  'update:historicalEditVisible',
  'update:standardEditVisible',
  'update:historyVisible',
  'update:addVisible',
  'save-historical',
  'save-standard',
  'add-root',
])
</script>
