import http from './http'

export const getDdlHistory = (params) => http.get('/ddl-history', { params })
export const executeDdlHistory = (id, payload) => http.post(`/ddl-history/${encodeURIComponent(id)}/execute`, payload)
export const downloadDdlHistory = (id) => http.get(`/ddl-history/${encodeURIComponent(id)}/download`, { responseType: 'blob' })
export const deleteDdlHistory = (id) => http.delete(`/ddl-history/${encodeURIComponent(id)}`)
