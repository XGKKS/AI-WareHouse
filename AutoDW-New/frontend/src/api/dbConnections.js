import http from './http'

export const getDbConnections = () => http.get('/db-connections')
export const createDbConnection = (payload) => http.post('/db-connections', payload)
export const updateDbConnection = (id, payload) => http.put(`/db-connections/${encodeURIComponent(id)}`, payload)
export const testDbConnection = (id) => http.post(`/db-connections/${encodeURIComponent(id)}/test`)
export const deleteDbConnection = (id) => http.delete(`/db-connections/${encodeURIComponent(id)}`)
