<template>
  <aside class="sidebar">
    <div class="logo">
      <div class="logo-icon"><DataAnalysis /></div>
      <div>
        <div class="logo-text">数仓建表助手</div>
        <div class="logo-sub">AutoDW-为规范而生</div>
      </div>
    </div>
    <nav class="nav-menu">
      <div
        v-for="item in menuItems"
        :key="item.key"
        class="nav-item"
        :class="{ active: activeMenu === item.key }"
        @click="$emit('select-menu', item.key)"
      >
        <span class="nav-icon"><component :is="item.icon" /></span>
        <span class="nav-text">{{ item.label }}</span>
      </div>
    </nav>
  </aside>
  <div class="main-container">
    <header class="header">
      <div class="header-title">{{ pageTitle }}</div>
      <div class="header-actions">
        <el-button circle @click="$emit('open-settings')"><span>⚙️</span></el-button>
      </div>
    </header>
    <slot />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Clock, DataAnalysis, Document, Lightning, Tickets, TrendCharts } from '@element-plus/icons-vue'

const props = defineProps({ activeMenu: { type: String, required: true } })
defineEmits(['select-menu', 'open-settings'])

const menuItems = [
  { key: 'config', label: '基础配置', icon: Tickets },
  { key: 'standards', label: '规范管理', icon: Document },
  { key: 'batch', label: '建表生成', icon: Lightning },
  { key: 'history', label: '建表历史', icon: Clock },
  { key: 'governance', label: '词根治理', icon: TrendCharts },
]

const pageTitle = computed(
  () =>
    ({
      config: '基础配置',
      standards: '开发规范管理',
      governance: '词根治理',
      batch: '建表生成',
      history: '建表历史',
    })[props.activeMenu] || '单一建表',
)
</script>
