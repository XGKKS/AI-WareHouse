import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus/es/components/message/index.mjs'
import { ElMessageBox } from 'element-plus/es/components/message-box/index.mjs'
import {
  createDbConnection,
  deleteDbConnection as deleteDbConnectionApi,
  getDbConnections,
  testDbConnection as testDbConnectionApi,
  updateDbConnection,
} from '../api/dbConnections'

const defaultDbPort = (dbType) => ({ mysql: 3306, postgresql: 5432, oracle: 1521, dm: 5236 })[dbType] || 3306

export function useDbConnections() {
  const dbConnections = ref([])
  const testingDbConnectionId = ref('')
  const dbConnectionDialogVisible = ref(false)
  const editingDbConnectionId = ref('')
  const dbConnectionForm = reactive({
    name: '',
    db_type: 'mysql',
    host: '',
    port: 3306,
    database: '',
    username: '',
    password: '',
  })

  const loadDbConnections = async () => {
    try {
      const response = await getDbConnections()
      if (response.data.code === 0) dbConnections.value = response.data.data || []
    } catch {
      ElMessage.error('加载数据库连接失败')
    }
  }

  const showDbConnectionDialog = (connection = null) => {
    editingDbConnectionId.value = connection?.id || ''
    dbConnectionForm.name = connection?.name || ''
    dbConnectionForm.db_type = connection?.db_type || 'mysql'
    dbConnectionForm.host = connection?.host || ''
    dbConnectionForm.port = connection?.port || defaultDbPort(dbConnectionForm.db_type)
    dbConnectionForm.database = connection?.database || ''
    dbConnectionForm.username = connection?.username || ''
    dbConnectionForm.password = ''
    dbConnectionDialogVisible.value = true
  }

  watch(
    () => dbConnectionForm.db_type,
    (dbType) => {
      dbConnectionForm.port = defaultDbPort(dbType)
    },
  )

  const saveDbConnection = async () => {
    if (
      !dbConnectionForm.name ||
      !dbConnectionForm.db_type ||
      !dbConnectionForm.host ||
      !dbConnectionForm.port ||
      !dbConnectionForm.database
    ) {
      ElMessage.warning('请填写完整的数据库连接配置')
      return
    }

    try {
      const payload = { ...dbConnectionForm }
      const response = editingDbConnectionId.value
        ? await updateDbConnection(editingDbConnectionId.value, payload)
        : await createDbConnection(payload)
      if (response.data.code !== 0) {
        ElMessage.error(response.data.message || '数据库连接保存失败')
        return
      }
      ElMessage.success(response.data.message || '数据库连接保存成功')
      dbConnectionDialogVisible.value = false
      await loadDbConnections()
    } catch {
      ElMessage.error('数据库连接保存失败')
    }
  }

  const testDbConnection = async (connection) => {
    testingDbConnectionId.value = connection.id
    try {
      const response = await testDbConnectionApi(connection.id)
      response.data.code === 0
        ? ElMessage.success(response.data.message || '数据库连接成功')
        : ElMessage.error(response.data.message || '数据库连接失败')
    } catch {
      ElMessage.error('数据库连接测试失败')
    } finally {
      testingDbConnectionId.value = ''
    }
  }

  const deleteDbConnection = async (connection) => {
    try {
      await ElMessageBox.confirm(`确定删除数据库连接「${connection.name}」吗？`, '提示', { type: 'warning' })
      const response = await deleteDbConnectionApi(connection.id)
      if (response.data.code === 0) {
        ElMessage.success(response.data.message || '删除成功')
        await loadDbConnections()
      } else {
        ElMessage.error(response.data.message || '删除失败')
      }
    } catch (error) {
      if (error !== 'cancel') ElMessage.info('已取消删除')
    }
  }

  return {
    dbConnections,
    testingDbConnectionId,
    dbConnectionDialogVisible,
    dbConnectionForm,
    loadDbConnections,
    showDbConnectionDialog,
    saveDbConnection,
    testDbConnection,
    deleteDbConnection,
  }
}
