import http from './http'

export const startTextGeneration = (payload) => http.post('/text-generate-ddl-task', payload)

export const startBatchGeneration = (formData) => (
  http.post('/batch-generate-ddl', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
)

export const getGenerationProgress = (taskId) => (
  http.get(`/progress/${encodeURIComponent(taskId)}`)
)

export const getGenerationResult = (taskId) => (
  http.get(`/batch-result/${encodeURIComponent(taskId)}`)
)

export const cancelGenerationTask = (taskId) => (
  http.post(`/batch-task/${encodeURIComponent(taskId)}/cancel`)
)
