import { ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'

vi.mock('../src/api/generationTasks', () => ({
  cancelGenerationTask: vi.fn(),
  getGenerationProgress: vi.fn(),
  getGenerationResult: vi.fn(),
}))

import { useGenerationTask } from '../src/composables/useGenerationTask'

function createTask() {
  const notify = { error: vi.fn(), info: vi.fn(), success: vi.fn(), warning: vi.fn() }
  const task = useGenerationTask({
    generationMode: ref('text'),
    parsedBatchTables: ref([]),
    buildCompletedMilestones: () => [],
    notify,
  })
  return { task, notify }
}

describe('useGenerationTask', () => {
  it('initializes a text-generation task with clean progress state', () => {
    const { task } = createTask()
    task.batchResult.value = { stale: true }
    task.batchNewRoots.value = [{ chinese_name: '旧词根' }]

    task.resetGenerationTaskState()

    expect(task.batchGenerating.value).toBe(true)
    expect(task.batchProgress.value).toBe('输入解析中...')
    expect(task.batchProgressPercent.value).toBe(0)
    expect(task.batchResult.value).toBeNull()
    expect(task.batchNewRoots.value).toEqual([])
    expect(task.currentTaskId.value).toMatch(/^task_\d+_/)
  })

  it('does not call the cancel endpoint when no task is running', async () => {
    const { task, notify } = createTask()

    await task.cancelBatchTask()

    expect(notify.warning).toHaveBeenCalledWith('没有正在执行的任务')
  })
})
