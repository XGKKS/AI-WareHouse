import { computed, reactive, ref } from 'vue'
import { formatRootSnapshot, mergeRootLists, normalizeRootItem } from './rootCatalogUtils'

export function useRootCatalog() {
  const standardRoots = ref([])
  const historicalRoots = ref([])
  const rootSearchQuery = ref('')
  const standardRootSearchQuery = ref('')
  const addRootDialogVisible = ref(false)
  const addRootTarget = ref('historical')
  const editRootDialogVisible = ref(false)
  const standardRootEditDialogVisible = ref(false)
  const standardRootHistoryDialogVisible = ref(false)
  const editHistoricalRootIndex = ref(-1)
  const editingStandardRootId = ref('')
  const currentStandardRootTitle = ref('')
  const currentStandardRootHistory = ref([])
  const addRootForm = reactive({
    businessDomain: '',
    domainCode: '',
    chineseName: '',
    fullRoot: '',
    abbrRoot: '',
    recommendedType: '',
  })
  const editingRoot = reactive(normalizeRootItem())
  const editingStandardRoot = reactive(normalizeRootItem())
  const filterRoots = (roots, query) =>
    !query
      ? roots
      : roots.filter((root) =>
          [root.chinese_name, root.full_root, root.abbr_root].some((value) =>
            value?.toLowerCase().includes(query.toLowerCase()),
          ),
        )
  const filteredHistoricalRoots = computed(() => filterRoots(historicalRoots.value, rootSearchQuery.value))
  const filteredStandardRoots = computed(() => filterRoots(standardRoots.value, standardRootSearchQuery.value))
  const showAddRootDialog = (target = 'historical') => {
    addRootTarget.value = target
    addRootDialogVisible.value = true
    Object.assign(addRootForm, {
      businessDomain: '',
      domainCode: '',
      chineseName: '',
      fullRoot: '',
      abbrRoot: '',
      recommendedType: '',
    })
  }
  const editHistoricalRoot = (root) => {
    editHistoricalRootIndex.value = historicalRoots.value.indexOf(root)
    Object.assign(editingRoot, normalizeRootItem(root))
    editRootDialogVisible.value = true
  }
  const editStandardRoot = (root) => {
    const normalized = normalizeRootItem(root)
    editingStandardRootId.value = normalized.root_id
    Object.assign(editingStandardRoot, normalized)
    standardRootEditDialogVisible.value = true
  }
  const showStandardRootHistory = (root) => {
    const normalized = normalizeRootItem(root)
    currentStandardRootTitle.value = `修改记录 - ${normalized.chinese_name || normalized.full_root || '标准词根'}`
    currentStandardRootHistory.value = [...normalized.change_history].reverse()
    standardRootHistoryDialogVisible.value = true
  }
  return {
    standardRoots,
    historicalRoots,
    rootSearchQuery,
    standardRootSearchQuery,
    addRootDialogVisible,
    addRootTarget,
    addRootForm,
    editRootDialogVisible,
    standardRootEditDialogVisible,
    standardRootHistoryDialogVisible,
    editingRoot,
    editingStandardRoot,
    currentStandardRootTitle,
    currentStandardRootHistory,
    filteredHistoricalRoots,
    filteredStandardRoots,
    showAddRootDialog,
    editHistoricalRoot,
    editStandardRoot,
    showStandardRootHistory,
    formatRootSnapshot,
    mergeRootLists,
    normalizeRootItem,
  }
}
