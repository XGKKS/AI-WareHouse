<template>
  <el-form :model="model" label-width="100px">
    <el-form-item label="业务域"><el-input v-model="model.business_domain" /></el-form-item>
    <el-form-item label="域编码"><el-input v-model="model.domain_code" /></el-form-item>
    <el-form-item label="中文名称"><el-input v-model="model.chinese_name" /></el-form-item>
    <el-form-item label="词根全称"><el-input v-model="model.full_root" /></el-form-item>
    <el-form-item label="缩写词根"><el-input v-model="model.abbr_root" /></el-form-item>
    <el-form-item label="推荐类型"><el-input v-model="model.recommended_type" /></el-form-item>
  </el-form>
</template>

<script setup>
defineProps({ model: { type: Object, required: true } })
</script>
