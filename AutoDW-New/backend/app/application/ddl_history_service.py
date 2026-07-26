from datetime import datetime


class DdlHistoryService:
    def __init__(self, repository, get_connection, execute_ddl, logger):
        self._repository = repository
        self._get_connection = get_connection
        self._execute_ddl = execute_ddl
        self._logger = logger

    def list(self, limit):
        return {"code": 0, "data": self._repository.list(limit)}

    def delete(self, record_id):
        return {"code": 0, "message": "删除成功"} if self._repository.delete(record_id) else {"code": 1, "message": "删除失败"}

    def find(self, record_id):
        return next((item for item in self._repository.list(100) if item.get("id") == record_id), None)

    def execute(self, record_id, connection_id):
        record = self.find(record_id)
        if not record:
            return {"code": 1, "message": "历史记录不存在"}
        connection = self._get_connection(connection_id, include_password=True)
        if not connection:
            return {"code": 1, "message": "数据库连接不存在"}
        if record.get("db_type") != connection.get("db_type"):
            return {"code": 1, "message": "SQL脚本数据库类型与连接类型不匹配"}
        try:
            result = self._execute_ddl(connection, record.get("ddl", ""))
            self._record_execution(record_id, connection, result.get("success", False), result.get("message", ""), result.get("executed_count", 0))
            return {"code": 0 if result.get("success") else 1, "data": result, "message": result.get("message", "")}
        except Exception as error:
            self._logger.error(f"执行历史建表SQL失败: {error}")
            self._record_execution(record_id, connection, False, str(error), 0)
            return {"code": 1, "message": f"执行失败: {error}"}

    def _record_execution(self, record_id, connection, success, message, executed_count):
        self._repository.update_execution(record_id, {"status": "success" if success else "failed", "time": datetime.now().isoformat(), "connection_name": connection.get("name", ""), "message": message, "executed_count": executed_count})
