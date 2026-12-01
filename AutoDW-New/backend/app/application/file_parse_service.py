class FileParseService:
    """Selects the existing parser for a workspace upload."""

    def __init__(self, parse_excel_roots, parse_excel_text, parse_docx, parse_csv_roots, parse_csv_text, parse_roots_text, logger):
        self._parse_excel_roots = parse_excel_roots
        self._parse_excel_text = parse_excel_text
        self._parse_docx = parse_docx
        self._parse_csv_roots = parse_csv_roots
        self._parse_csv_text = parse_csv_text
        self._parse_roots_text = parse_roots_text
        self._logger = logger

    def parse(self, filename, content, parse_type):
        self._logger.info("解析文件请求: %s, 解析类型: %s", filename, parse_type)
        normalized_filename = str(filename or "").lower()
        try:
            if normalized_filename.endswith(".xlsx"):
                parsed = self._parse_excel_roots(content) if parse_type == "roots" else self._parse_excel_text(content)
            elif normalized_filename.endswith(".docx"):
                parsed = self._parse_docx(content)
            elif normalized_filename.endswith(".csv"):
                parsed = self._parse_csv_roots(content) if parse_type == "roots" else self._parse_csv_text(content)
            elif normalized_filename.endswith(".txt"):
                text = content.decode("utf-8")
                parsed = self._parse_roots_text(text) if parse_type == "roots" else text
            else:
                raise ValueError("不支持的文件类型")
            return {"code": 0, "data": parsed}
        except Exception as error:
            self._logger.error("文件解析失败: %s", error)
            raise ValueError(f"文件解析失败: {error}") from error
