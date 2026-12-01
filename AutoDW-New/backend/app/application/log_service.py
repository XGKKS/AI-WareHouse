class LogService:
    def __init__(self, repository, current_filename, logger):
        self._repository = repository
        self._current_filename = current_filename
        self._logger = logger

    def recent(self, lines):
        self._logger.info("获取日志请求: 最近 %s 行", lines)
        try:
            content = self._repository.read_current(self._current_filename())
            if content is None:
                return {"code": 0, "data": "", "total_lines": 0, "message": "日志文件不存在"}
            return {"code": 0, "data": "".join(content[-lines:]), "total_lines": len(content)}
        except Exception as error:
            self._logger.error("读取日志失败: %s", error)
            return {"code": 1, "message": f"读取日志失败: {error}"}

    def list_files(self):
        self._logger.info("获取日志文件列表请求")
        try:
            return {"code": 0, "data": self._repository.list_files()}
        except Exception as error:
            self._logger.error("获取日志文件列表失败: %s", error)
            return {"code": 1, "message": str(error)}

    def read_file(self, filename):
        self._logger.info("读取日志文件: %s", filename)
        try:
            content = self._repository.read_named(filename)
            return {"code": 0, "data": "".join(content)} if content is not None else {"code": 1, "message": "文件不存在"}
        except Exception as error:
            self._logger.error("读取日志文件失败: %s", error)
            return {"code": 1, "message": str(error)}
