import io

import openpyxl


class WorkspaceTemplateService:
    """Builds downloadable Excel templates for workspace workflows."""

    def __init__(self, logger):
        self._logger = logger

    def root_template(self):
        self._logger.info("下载词根模板请求")
        return self._build_workbook(
            "词根模板",
            ["业务域", "域编码", "中文名称", "全称词根", "缩写词根", "推荐类型"],
            [
                ["客户", "cust", "客户", "customer", "cust", "VARCHAR(64)"],
                ["订单", "ord", "订单", "order", "ord", "INT"],
                ["产品", "prod", "产品", "product", "prod", "VARCHAR(128)"],
            ],
        )

    def batch_template(self):
        self._logger.info("下载批量建表模板请求")
        return self._build_workbook(
            "批量建表",
            ["表名", "表分层", "主题域", "字段名", "推荐字段类型"],
            [
                ["订单明细表", "dwd", "order", "订单ID", "VARCHAR(64)"],
                ["订单明细表", "dwd", "", "用户ID", "VARCHAR(64)"],
                ["订单明细表", "dwd", "", "订单金额", "DECIMAL(12,2)"],
                ["订单明细表", "dwd", "", "下单时间", "DATETIME"],
                ["产品维度表", "dim", "prod", "产品ID", "VARCHAR(64)"],
                ["产品维度表", "dim", "", "产品名称", "VARCHAR(128)"],
                ["产品维度表", "dim", "", "产品分类", "VARCHAR(32)"],
                ["销售汇总表", "dws", "mkt", "统计日期", "DATE"],
                ["销售汇总表", "dws", "", "销售总额", "DECIMAL(15,2)"],
            ],
        )

    @staticmethod
    def _build_workbook(title, headers, rows):
        workbook = openpyxl.Workbook()
        worksheet = workbook.active
        worksheet.title = title
        for column, header in enumerate(headers, 1):
            cell = worksheet.cell(row=1, column=column, value=header)
            cell.font = openpyxl.styles.Font(bold=True)
        for row_number, row in enumerate(rows, 2):
            for column, value in enumerate(row, 1):
                worksheet.cell(row=row_number, column=column, value=value)
        for column_cells in worksheet.columns:
            width = max(len(str(cell.value or "")) for cell in column_cells)
            worksheet.column_dimensions[column_cells[0].column_letter].width = min(width + 2, 50)
        output = io.BytesIO()
        workbook.save(output)
        output.seek(0)
        return output
