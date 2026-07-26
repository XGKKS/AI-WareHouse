import http from './http'

export const getPromptSegments = () => http.get('/prompt-segments')

export const savePromptSegments = (segments) => http.post('/prompt-segments', { segments })

export const savePromptSegment = (segmentKey, segment) => (
  http.put(`/prompt-segments/${encodeURIComponent(segmentKey)}`, segment)
)

export const resetPromptSegments = () => http.post('/prompt-segments/reset')

export const resetPromptSegment = (segmentKey) => (
  http.post(`/prompt-segments/${encodeURIComponent(segmentKey)}/reset`)
)
