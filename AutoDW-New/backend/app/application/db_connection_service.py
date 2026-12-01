import uuid
from datetime import datetime


class DbConnectionService:
    def __init__(self, repository, encrypt_password, decrypt_password, test, logger):
        self._repository = repository
        self._encrypt_password = encrypt_password
        self._decrypt_password = decrypt_password
        self._test = test
        self._logger = logger

    def list(self):
        return {"code": 0, "data": [self._public(record) for record in self._repository.load()]}

    def save(self, data, connection_id=None):
        try:
            records = self._repository.load()
            existing = next((record for record in records if record.get("id") == connection_id), None) if connection_id else None
            if connection_id and not existing:
                return {"code": 1, "message": "数据库连接不存在"}
            encrypted_password = existing.get("password_encrypted", "") if existing else ""
            if data.password:
                encrypted_password = self._encrypt_password(data.password)
            record = {
                "id": connection_id or str(uuid.uuid4())[:8],
                "name": data.name, "db_type": data.db_type, "host": data.host,
                "port": data.port, "database": data.database, "username": data.username,
                "password_encrypted": encrypted_password, "updated_at": datetime.now().isoformat(),
            }
            if existing:
                records[records.index(existing)] = record
            else:
                record["created_at"] = datetime.now().isoformat()
                records.insert(0, record)
            self._repository.save(records)
            return {"code": 0, "data": self._public(record), "message": "数据库连接更新成功" if connection_id else "数据库连接保存成功"}
        except Exception as error:
            self._logger.error(f"保存数据库连接失败: {error}")
            return {"code": 1, "message": f"保存失败: {error}"}

    def test_connection(self, connection_id):
        connection = self.get(connection_id, include_password=True)
        if not connection:
            return {"code": 1, "message": "数据库连接不存在"}
        try:
            result = self._test(connection)
            return {"code": 0 if result.get("success") else 1, "message": result.get("message", "")}
        except Exception as error:
            self._logger.error(f"测试数据库连接失败: {error}")
            return {"code": 1, "message": f"测试连接失败: {error}"}

    def delete(self, connection_id):
        connections = self._repository.load()
        remaining = [item for item in connections if item.get("id") != connection_id]
        if len(remaining) == len(connections):
            return {"code": 1, "message": "数据库连接不存在"}
        self._repository.save(remaining)
        return {"code": 0, "message": "数据库连接删除成功"}

    def get(self, connection_id, include_password=False):
        record = next((item for item in self._repository.load() if item.get("id") == connection_id), None)
        if not record:
            return None
        result = self._public(record)
        if include_password:
            result["password"] = self._decrypt_password(record.get("password_encrypted", ""))
        return result

    @staticmethod
    def _public(record):
        result = dict(record)
        encrypted_password = result.pop("password_encrypted", "")
        result.pop("jdbc_url", None)
        result.pop("driver_class", None)
        result.pop("driver_path", None)
        result["has_password"] = bool(encrypted_password)
        return result
