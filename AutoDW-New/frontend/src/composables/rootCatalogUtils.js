export const normalizeRootItem = (item = {}) => ({
  business_domain: item.business_domain?.trim?.() || '',
  domain_code: item.domain_code?.trim?.() || '',
  chinese_name: item.chinese_name?.trim?.() || '',
  full_root: item.full_root?.trim?.() || '',
  abbr_root: item.abbr_root?.trim?.() || '',
  recommended_type: item.recommended_type?.trim?.() || '',
  root_id: item.root_id || '',
  usage_count: Number(item.usage_count || item.source_count || 1),
  updated_at: item.updated_at || '',
  created_at: item.created_at || '',
  governance_status: item.governance_status || '',
  merged_from: Array.isArray(item.merged_from) ? item.merged_from : [],
  change_history: Array.isArray(item.change_history) ? item.change_history : [],
})

const buildRootIdentity = (item = {}) => {
  const normalized = normalizeRootItem(item)
  return [
    normalized.business_domain.toLowerCase(),
    normalized.domain_code.toLowerCase(),
    normalized.chinese_name.toLowerCase(),
    normalized.full_root.toLowerCase(),
    normalized.abbr_root.toLowerCase(),
    normalized.recommended_type.toLowerCase(),
  ].join('|')
}

export const mergeRootLists = (baseRoots = [], incomingRoots = []) => {
  const mergedMap = new Map(baseRoots.map((item) => [buildRootIdentity(item), normalizeRootItem(item)]))
  incomingRoots.forEach((item) => {
    const normalized = normalizeRootItem(item)
    if (normalized.chinese_name) mergedMap.set(buildRootIdentity(normalized), normalized)
  })
  return [...mergedMap.values()]
}

export const formatRootSnapshot = (snapshot = {}) => {
  const normalized = normalizeRootItem(snapshot)
  return [
    normalized.business_domain || '-',
    normalized.chinese_name || '-',
    normalized.full_root || '-',
    normalized.abbr_root || '-',
    normalized.recommended_type || '-',
  ].join(' / ')
}
