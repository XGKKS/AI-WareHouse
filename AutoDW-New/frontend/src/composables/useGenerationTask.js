import { onUnmounted, ref } from 'vue'
import { cancelGenerationTask, getGenerationProgress, getGenerationResult } from '../api/generationTasks'

const createTaskId = () => `task_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`

export function useGenerationTask({ generationMode, parsedBatchTables, buildCompletedMilestones, notify }) {
  const batchGenerating = ref(false)
  const batchProgress = ref('')
  const batchProgressPercent = ref(0)
  const batchResult = ref(null)
  const batchNewRoots = ref([])
  const currentTaskId = ref('')
  const realProgress = ref(null)
  const fieldStats = ref(null)
  const fieldProgress = ref(null)
  let progressPollingInterval = null
  let fallbackProgressInterval = null

  const stopProgressPolling = () => {
    if (progressPollingInterval) {
      clearInterval(progressPollingInterval)
      progressPollingInterval = null
    }
    if (fallbackProgressInterval) {
      clearInterval(fallbackProgressInterval)
      fallbackProgressInterval = null
    }
  }

  const resetGenerationTaskState = () => {
    batchGenerating.value = true
    batchProgress.value = generationMode.value === 'text' ? '输入解析中...' : '准备中...'
    batchProgressPercent.value = 0
    batchResult.value = null
    batchNewRoots.value = []
    currentTaskId.value = createTaskId()
    realProgress.value = null
    fieldStats.value = null
    fieldProgress.value = null
  }

  const fetchBatchResult = async () => {
    if (!currentTaskId.value) return
    let shouldStopPolling = false

    try {
      const response = await getGenerationResult(currentTaskId.value)
      if (response.data.code === 0) {
        shouldStopPolling = true
        batchResult.value = response.data.data
        batchProgress.value = `完成 (${batchResult.value.success_count}/${batchResult.value.total_tables})`
        batchProgressPercent.value = 100
        realProgress.value = {
          ...(realProgress.value || {}),
          current: 8,
          total: 8,
          stage: batchProgress.value,
          overall_progress: 100,
          milestones: buildCompletedMilestones(),
        }

        if (batchResult.value.new_roots?.length) {
          batchNewRoots.value = batchResult.value.new_roots
        }
        if (batchResult.value.field_stats) {
          fieldStats.value = batchResult.value.field_stats
        }
        notify.success(generationMode.value === 'text' ? '生成完成' : '批量生成完成')
      } else if (response.data.code !== 1 || response.data.message !== '任务处理中或不存在') {
        shouldStopPolling = true
        batchProgress.value = `任务执行失败: ${response.data.message || '未知错误'}`
        notify.error(response.data.message || '任务执行失败')
      }
    } catch (error) {
      console.error('获取任务结果失败:', error)
    } finally {
      if (shouldStopPolling) {
        stopProgressPolling()
        batchGenerating.value = false
        currentTaskId.value = ''
      }
    }
  }

  const startProgressPolling = () => {
    if (progressPollingInterval) clearInterval(progressPollingInterval)

    progressPollingInterval = setInterval(async () => {
      if (!currentTaskId.value) return

      try {
        const response = await getGenerationProgress(currentTaskId.value)
        if (response.data.code === 0 && response.data.data) {
          const progress = response.data.data
          realProgress.value = progress

          if (fallbackProgressInterval) {
            clearInterval(fallbackProgressInterval)
            fallbackProgressInterval = null
          }

          const {
            current,
            total,
            table_name: tableName,
            new_roots: newRoots,
            stage,
            overall_progress: overallProgress,
            matched_count: matchedCount,
            unmatched_count: unmatchedCount,
            total_fields: totalFields,
            field_progress: currentFieldProgress,
          } = progress

          batchProgress.value =
            stage ||
            (tableName ? `生成中 ${current}/${total}，表名：${tableName}` : `生成中 ${current}/${total}，请稍等...`)
          batchProgressPercent.value =
            overallProgress !== undefined ? overallProgress : Math.round((current / total) * 100)

          if (matchedCount !== undefined || unmatchedCount !== undefined || totalFields !== undefined) {
            fieldStats.value = {
              matched_count: matchedCount,
              unmatched_count: unmatchedCount,
              total_fields: totalFields,
            }
          }
          if (currentFieldProgress) fieldProgress.value = currentFieldProgress
          if (newRoots?.length) batchNewRoots.value = newRoots

          if (progress.failed || progress.cancelled) {
            stopProgressPolling()
            batchGenerating.value = false
            batchProgress.value =
              progress.stage || (progress.cancelled ? '任务已终止' : `任务执行失败: ${progress.message || '未知错误'}`)
            progress.cancelled
              ? notify.info(progress.message || '任务已终止')
              : notify.error(progress.message || '任务执行失败')
            currentTaskId.value = ''
          } else if (current >= total) {
            await fetchBatchResult()
          }
        } else if (response.data.code === 1) {
          await fetchBatchResult()
        }
      } catch (error) {
        console.error('获取进度失败:', error)
      }
    }, 500)
  }

  const startFallbackProgress = () => {
    if (fallbackProgressInterval) clearInterval(fallbackProgressInterval)
    const totalTables = parsedBatchTables.value.length
    let fakeProgress = 0

    fallbackProgressInterval = setInterval(() => {
      if (realProgress.value || fakeProgress >= totalTables) return
      fakeProgress += 1
      const tableName = parsedBatchTables.value[fakeProgress - 1]?.tableName || '未知表'
      batchProgress.value = `生成中 ${fakeProgress}/${totalTables}，表名：${tableName}`
      batchProgressPercent.value = Math.round((fakeProgress / totalTables) * 100)
    }, 1000)
  }

  const cancelBatchTask = async () => {
    if (!currentTaskId.value) {
      notify.warning('没有正在执行的任务')
      return
    }

    try {
      const response = await cancelGenerationTask(currentTaskId.value)
      if (response.data.code === 0) {
        notify.info('任务已终止')
        batchGenerating.value = false
        batchProgress.value = '任务已终止'
        stopProgressPolling()
        currentTaskId.value = ''
      } else {
        notify.error(response.data.message || '终止任务失败')
      }
    } catch (error) {
      notify.error(
        `终止任务失败: ${error.response?.data?.message || error.response?.data?.detail || error.message || '未知错误'}`,
      )
    }
  }

  onUnmounted(stopProgressPolling)

  return {
    batchGenerating,
    batchProgress,
    batchProgressPercent,
    batchResult,
    batchNewRoots,
    currentTaskId,
    realProgress,
    fieldStats,
    fieldProgress,
    cancelBatchTask,
    fetchBatchResult,
    resetGenerationTaskState,
    startFallbackProgress,
    startProgressPolling,
    stopProgressPolling,
  }
}
