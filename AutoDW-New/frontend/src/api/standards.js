import http from './http'

export const getStandards = () => http.get('/standards')
export const createStandard = (payload) => http.post('/standards', payload)
export const updateStandard = (id, payload) => http.put(`/standards/${encodeURIComponent(id)}`, payload)
export const deleteStandard = (id) => http.delete(`/standards/${encodeURIComponent(id)}`)
export const setStandardActive = (id, active) => http.put(`/standards/${encodeURIComponent(id)}/${active ? 'activate' : 'deactivate'}`)
export const resetStandards = () => http.post('/standards/reset')
export const uploadStandards = (formData) => http.post('/standards/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
