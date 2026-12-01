import { describe, expect, it, vi } from 'vitest'

vi.mock('../src/api/dbConnections', () => ({
  createDbConnection: vi.fn(),
  deleteDbConnection: vi.fn(),
  getDbConnections: vi.fn(),
  testDbConnection: vi.fn(),
  updateDbConnection: vi.fn(),
}))

vi.mock('element-plus/es/components/message/index.mjs', () => ({
  ElMessage: { error: vi.fn(), info: vi.fn(), success: vi.fn(), warning: vi.fn() },
}))

vi.mock('element-plus/es/components/message-box/index.mjs', () => ({
  ElMessageBox: { confirm: vi.fn() },
}))

import { createDbConnection, deleteDbConnection, getDbConnections } from '../src/api/dbConnections'
import { ElMessage } from 'element-plus/es/components/message/index.mjs'
import { ElMessageBox } from 'element-plus/es/components/message-box/index.mjs'
import { useDbConnections } from '../src/composables/useDbConnections'

describe('useDbConnections', () => {
  it('opens a new connection form with database defaults', () => {
    const connections = useDbConnections()

    connections.showDbConnectionDialog()

    expect(connections.dbConnectionDialogVisible.value).toBe(true)
    expect(connections.dbConnectionForm).toMatchObject({ db_type: 'mysql', port: 3306, password: '' })
  })

  it('validates required values before creating a connection', async () => {
    const connections = useDbConnections()

    await connections.saveDbConnection()

    expect(createDbConnection).not.toHaveBeenCalled()
    expect(ElMessage.warning).toHaveBeenCalledWith('请填写完整的数据库连接配置')
  })

  it('refreshes the list after saving a new connection', async () => {
    createDbConnection.mockResolvedValue({ data: { code: 0, message: '已保存' } })
    getDbConnections.mockResolvedValue({ data: { code: 0, data: [{ id: 'conn-1' }] } })
    const connections = useDbConnections()
    Object.assign(connections.dbConnectionForm, {
      name: '测试库',
      db_type: 'postgresql',
      host: '127.0.0.1',
      port: 5432,
      database: 'dw',
    })
    connections.dbConnectionDialogVisible.value = true

    await connections.saveDbConnection()

    expect(createDbConnection).toHaveBeenCalledWith(expect.objectContaining({ name: '测试库', password: '' }))
    expect(connections.dbConnectionDialogVisible.value).toBe(false)
    expect(connections.dbConnections.value).toEqual([{ id: 'conn-1' }])
  })

  it('does not call the delete endpoint when deletion is cancelled', async () => {
    ElMessageBox.confirm.mockRejectedValue('cancel')
    const connections = useDbConnections()

    await connections.deleteDbConnection({ id: 'conn-1', name: '测试库' })

    expect(deleteDbConnection).not.toHaveBeenCalled()
  })
})
