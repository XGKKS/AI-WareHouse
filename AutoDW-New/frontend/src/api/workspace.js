import http from './http'

export const testLlmConnection = (payload) => http.post('/test-connection', payload)
export const downloadTemplate = () => http.get('/download-template', { responseType: 'blob' })
export const downloadBatchTemplate = () => http.get('/download-batch-template', { responseType: 'blob' })
export const parseFile = (formData) => http.post('/parse-file', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
export const saveNewRoots = (roots) => http.post('/save-new-roots', roots)
export const generateSingleDdl = (payload) => http.post('/generate-ddl', payload)
