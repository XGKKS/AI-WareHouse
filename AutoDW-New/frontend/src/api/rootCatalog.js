import http from './http'

export const getWordRoots = () => http.get('/word-roots')
export const saveWordRoots = (roots) => http.post('/word-roots', roots)
export const getStandardRoots = () => http.get('/standard-roots')
export const updateStandardRoot = (id, payload) => http.put(`/standard-roots/${encodeURIComponent(id)}`, payload)
export const deleteStandardRoot = (id) => http.delete(`/standard-roots/${encodeURIComponent(id)}`)
export const getHistoricalRoots = () => http.get('/historical-roots')
export const saveHistoricalRoots = (roots) => http.post('/historical-roots', roots)
export const clearHistoricalRoots = () => http.delete('/historical-roots')
export const getGovernanceProgress = (taskId) => http.get(`/governance/progress/${encodeURIComponent(taskId)}`)
export const runGovernance = (payload) => http.post('/governance/run', payload)
export const applyGovernance = (roots) => http.post('/governance/apply', roots)
