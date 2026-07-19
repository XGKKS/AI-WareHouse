from unittest.mock import patch

import requests

from app import main
from app.processors.field_processor import FieldInfo, FieldProcessor


class FakeFieldProcessor:
    def __init__(self, *args, **kwargs):
        self.kwargs = kwargs

    def build_field_mapping(self, file_content=None, tables_data=None):
        assert file_content is None
        assert tables_data == {
            "test_table": {
                "layer": "dim",
                "fields": [{"name": "test_field", "type": "VARCHAR(255)"}],
            }
        }
        field_mapping = {"test_field": ("work_area", "VARCHAR(255)")}
        field_stats = {"matched_count": 1, "unmatched_count": 0, "total_fields": 1}
        root_translations = {"test_field": "work_area"}
        return tables_data, field_mapping, field_stats, root_translations

    def generate_all_ddl(self, tables_data, field_mapping, db_type, root_match_priority, standards_content):
        return {
            "test_table": "CREATE TABLE `dim_plan` (\n    `work_area` VARCHAR(255) COMMENT 'test_field'\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='test_table';"
        }


class FailingFieldProcessor:
    def __init__(self, *args, **kwargs):
        pass

    def build_field_mapping(self, file_content=None, tables_data=None):
        raise RuntimeError("mock field-level failure")


class PartialFailureFieldProcessor:
    def __init__(self, *args, **kwargs):
        pass

    def build_field_mapping(self, file_content=None, tables_data=None):
        field_mapping = {
            "good_field": ("good_field", "VARCHAR(255)"),
            "bad_field": ("bad_field", "VARCHAR(255)"),
        }
        field_stats = {"matched_count": 2, "unmatched_count": 0, "total_fields": 2}
        root_translations = {}
        return tables_data, field_mapping, field_stats, root_translations

    def generate_all_ddl(self, tables_data, field_mapping, db_type, root_match_priority, standards_content):
        return {
            "good_table": "CREATE TABLE `dim_good` (\n    `good_field` VARCHAR(255) COMMENT 'good_field'\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='good_table';",
            "bad_table": "-- 生成失败: 表名生成LLM调用失败: HTTP 429, token quota exhausted",
        }


class TokenErrorResponse:
    status_code = 429
    text = '{"error":{"message":"token quota exhausted"}}'

    def json(self):
        return {"error": {"message": "token quota exhausted"}}


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {"choices": [{"message": {"content": "ok"}}]}
        self.text = text

    def json(self):
        return self._payload


def _reset_state(task_id):
    main.task_results.pop(task_id, None)
    main.batch_cache.pop(task_id, None)
    main.progress_store.pop(task_id, None)
    main.task_cancel_flags.pop(task_id, None)
    main.task_validation_flags.pop(task_id, None)


def test_process_batch_task_uses_field_level_pipeline_without_table_fallback():
    task_id = "field_level_success"
    _reset_state(task_id)

    tables = {
        "test_table": {
            "layer": "dim",
            "fields": [{"name": "test_field", "type": "VARCHAR(255)"}],
        }
    }

    with patch("app.main.parse_batch_table_excel", return_value=tables),          patch("app.main.filter_and_prepare_roots", return_value=([], "")),          patch("app.main.generate_table_semantic_description", return_value=""),          patch("app.main.load_word_roots", return_value=[]),          patch("app.main.load_standards", return_value={"content": ""}),          patch("app.processors.field_processor.FieldProcessor", FakeFieldProcessor),          patch("app.main.process_single_table_for_batch", side_effect=AssertionError("table fallback should not run")):
        main.process_batch_task(
            task_id,
            b"excel-bytes",
            "key",
            "https://example.com",
            "test-model",
            "mysql",
            "full",
            enable_validation=False,
        )

    result = main.task_results[task_id]
    assert result["code"] == 0
    assert "work_area" in result["data"]["full_ddl"]


def test_process_batch_task_fails_fast_when_field_level_pipeline_errors():
    task_id = "field_level_failure"
    _reset_state(task_id)

    tables = {
        "test_table": {
            "layer": "dim",
            "fields": [{"name": "test_field", "type": "VARCHAR(255)"}],
        }
    }

    with patch("app.main.parse_batch_table_excel", return_value=tables),          patch("app.main.filter_and_prepare_roots", return_value=([], "")),          patch("app.main.generate_table_semantic_description", return_value=""),          patch("app.main.load_word_roots", return_value=[]),          patch("app.main.load_standards", return_value={"content": ""}),          patch("app.processors.field_processor.FieldProcessor", FailingFieldProcessor),          patch("app.main.process_single_table_for_batch", side_effect=AssertionError("table fallback should not run")):
        main.process_batch_task(
            task_id,
            b"excel-bytes",
            "key",
            "https://example.com",
            "test-model",
            "mysql",
            "full",
            enable_validation=False,
        )

    result = main.task_results[task_id]
    assert result["code"] == 1
    assert "字段级主流程失败" in result["message"]


def test_process_batch_task_returns_partial_success_when_one_table_fails():
    task_id = "field_level_partial_success"
    _reset_state(task_id)

    tables = {
        "good_table": {
            "layer": "dim",
            "fields": [{"name": "good_field", "type": "VARCHAR(255)"}],
        },
        "bad_table": {
            "layer": "dim",
            "fields": [{"name": "bad_field", "type": "VARCHAR(255)"}],
        },
    }

    with patch("app.main.parse_batch_table_excel", return_value=tables),          patch("app.main.filter_and_prepare_roots", return_value=([], "")),          patch("app.main.generate_table_semantic_description", return_value=""),          patch("app.main.load_word_roots", return_value=[]),          patch("app.main.load_standards", return_value={"content": ""}),          patch("app.processors.field_processor.FieldProcessor", PartialFailureFieldProcessor),          patch("app.main.process_single_table_for_batch", side_effect=AssertionError("table fallback should not run")):
        main.process_batch_task(
            task_id,
            b"excel-bytes",
            "key",
            "https://example.com",
            "test-model",
            "mysql",
            "full",
            enable_validation=False,
        )

    result = main.task_results[task_id]
    assert result["code"] == 0
    assert result["data"]["success_count"] == 1
    assert result["data"]["error_count"] == 1
    assert result["data"]["partial_success"] is True
    assert "good_field" in result["data"]["full_ddl"]
    assert "token quota exhausted" in result["data"]["errors"][0]


def test_llm_token_error_marks_only_affected_table_and_keeps_raw_error():
    processor = FieldProcessor(
        "key",
        "https://example.com",
        "test-model",
        word_roots=[
            {"chinese_name": "客户", "full_root": "customer", "abbr_root": "cust", "recommended_type": "VARCHAR(255)"},
            {"chinese_name": "订单", "full_root": "order", "abbr_root": "ord", "recommended_type": "VARCHAR(255)"},
        ],
        root_match_priority="full",
        max_workers=1,
    )
    processor._post_llm = lambda *args, **kwargs: TokenErrorResponse()

    tables = {
        "客户订单": {
            "layer": "dim",
            "fields": [{"name": "客户", "type": "VARCHAR(255)"}],
        },
        "异常表": {
            "layer": "dim",
            "fields": [{"name": "罕见字段", "type": "VARCHAR(255)"}],
        },
    }

    tables_data, field_mapping, _field_stats, _root_translations = processor.build_field_mapping(tables_data=tables)
    results = processor.generate_all_ddl(tables_data, field_mapping, "mysql", "full", "")

    assert results["客户订单"].startswith("CREATE TABLE")
    assert results["异常表"].startswith("-- 生成失败")
    assert "token quota exhausted" in results["异常表"]
    assert "重复" not in results["异常表"]


def test_missing_field_mapping_error_explains_tokenization_and_candidate():
    processor = FieldProcessor(
        "",
        "",
        "",
        word_roots=[
            {"chinese_name": "逾期", "full_root": "overdue", "abbr_root": "ovd", "recommended_type": "INT"},
            {"chinese_name": "完成", "full_root": "complete", "abbr_root": "cmp", "recommended_type": "INT"},
        ],
        root_match_priority="full",
    )
    processor.tokenize_all_fields_root_level = lambda groups: (
        {"逾期完成_1h内": ["逾期", "完成", "_", "1h", "内"]},
        ["逾期", "完成", "_", "1h", "内"],
    )
    processor.normalize_unmatched_roots_semantically = lambda roots: {}
    processor.translate_unmatched_roots_via_llm = lambda roots, semantic_root_map=None: {}

    field_mapping, _stats, _new_roots = processor.process_fields_root_level({
        "逾期完成_1h内": [FieldInfo("每日制度执行情况汇总表", "逾期完成_1h内", "INT", field_index=1)]
    })

    assert "逾期完成_1h内" not in field_mapping
    message = processor.field_errors["逾期完成_1h内"]
    assert "分词结果[逾期, 完成, _, 1h, 内]" in message
    assert "已翻译词根[逾期->overdue, 完成->complete, 1h->1h]" in message
    assert "缺失词根[内【】]" in message
    assert "实际生成英文名[overdue_complete_1h]" in message


def test_missing_field_mapping_error_shows_rejected_root_reason():
    processor = FieldProcessor(
        "",
        "",
        "",
        word_roots=[
            {"chinese_name": "计划", "full_root": "plan", "abbr_root": "plan", "recommended_type": "INT"},
            {"chinese_name": "井数", "full_root": "well_count", "abbr_root": "well_cnt", "recommended_type": "INT"},
        ],
        root_match_priority="abbr",
        abbr_max_len=4,
    )
    processor.tokenize_all_fields_root_level = lambda groups: (
        {"措施计划井数": ["措施", "计划", "井数"]},
        ["措施", "计划", "井数"],
    )
    processor.normalize_unmatched_roots_semantically = lambda roots: {}
    def reject_measure_root(roots, semantic_root_map=None):
        translations = {}
        for root in roots:
            if root == "措施":
                filtered = processor._filter_translation_by_priority(root, "measure")
                if filtered:
                    translations[root] = filtered
        return translations
    processor.translate_unmatched_roots_via_llm = reject_measure_root

    field_mapping, _stats, _new_roots = processor.process_fields_root_level({
        "措施计划井数": [FieldInfo("年度计划表", "措施计划井数", "INT", field_index=1)]
    })

    assert "措施计划井数" not in field_mapping
    message = processor.field_errors["措施计划井数"]
    assert "缺失词根[措施【" in message
    assert "longer than 4 characters" in message
    assert "已翻译词根[计划->plan, 井数->well_cnt]" in message


def test_complete_field_name_matches_standard_root_before_jieba_tokenization():
    processor = FieldProcessor(
        "",
        "",
        "",
        word_roots=[
            {"chinese_name": "支付方式", "full_root": "payment_method", "abbr_root": "pay_mtd", "recommended_type": "VARCHAR(32)"},
            {"chinese_name": "客户", "full_root": "customer", "abbr_root": "cust", "recommended_type": "VARCHAR(255)"},
            {"chinese_name": "名称", "full_root": "name", "abbr_root": "name", "recommended_type": "VARCHAR(255)"},
        ],
        root_match_priority="full",
    )
    tokenized_groups = []

    def fake_tokenize(groups):
        tokenized_groups.extend(groups.keys())
        return {"客户名称": ["客户", "名称"]}, ["客户", "名称"]

    processor.tokenize_all_fields_root_level = fake_tokenize

    field_mapping, stats, _new_roots = processor.process_fields_root_level({
        "支付方式": [FieldInfo("客户表", "支付方式", "VARCHAR(32)", field_index=1)],
        "客户名称": [FieldInfo("客户表", "客户名称", "VARCHAR(255)", field_index=2)],
    })

    assert tokenized_groups == ["客户名称"]
    assert processor.field_tokenization["支付方式"] == ["支付方式"]
    assert field_mapping["支付方式"][0] == "payment_method"
    assert field_mapping["客户名称"][0] == "customer_name"
    assert processor.root_translations["支付方式"] == "payment_method"
    assert stats["matched_count"] == 3
    assert stats["unmatched_count"] == 0
    assert stats["layer1_count"] == 2


def test_numeric_leading_standard_root_is_repaired_without_losing_matched_root():
    processor = FieldProcessor(
        "",
        "",
        "",
        word_roots=[
            {"chinese_name": "油站日登记执行汇总", "full_root": "oil_daily_reg_exec_summ", "abbr_root": "oil_reg_summ", "recommended_type": "VARCHAR(255)"},
            {"chinese_name": "逾期完成_12h以上", "full_root": "overdue_complete_12h_above", "abbr_root": "12h", "recommended_type": "VARCHAR(64)"},
        ],
        root_match_priority="abbr",
    )
    tables = {
        "油站日登记执行汇总表": {
            "layer": "dws",
            "fields": [{"name": "逾期完成_12h以上", "type": "VARCHAR(64)"}],
        }
    }

    tables_data, field_mapping, stats, _new_roots = processor.build_field_mapping(tables_data=tables)
    ddl = processor.generate_all_ddl(tables_data, field_mapping, "postgresql", "abbr", "")["油站日登记执行汇总表"]

    assert field_mapping["逾期完成_12h以上"][0] == "12h"
    assert processor.root_translations["逾期完成_12h以上"] == "12h"
    assert stats["matched_count"] == 1
    assert stats["unmatched_count"] == 0
    assert '"f_12h" VARCHAR(64)' in ddl
    assert 'COMMENT ON COLUMN "dws"."oil_reg_summ"."f_12h" IS \'逾期完成_12h以上\';' in ddl
    assert '"fld"' not in ddl


def test_non_chinese_tokens_are_reused_without_translation():
    processor = FieldProcessor(
        "",
        "",
        "",
        word_roots=[
            {"chinese_name": "逾期", "full_root": "overdue", "abbr_root": "overd", "recommended_type": "INT"},
            {"chinese_name": "完成", "full_root": "complete", "abbr_root": "comp", "recommended_type": "INT"},
        ],
        root_match_priority="abbr",
    )
    processor.tokenize_all_fields_root_level = lambda groups: (
        {"逾期完成_1h": ["逾期", "完成", "_", "1h"]},
        ["逾期", "完成", "_", "1h"],
    )

    field_mapping, stats, _new_roots = processor.process_fields_root_level({
        "逾期完成_1h": [FieldInfo("每日制度执行情况汇总表", "逾期完成_1h", "INT", field_index=1)]
    })

    assert field_mapping["逾期完成_1h"][0] == "overd_comp_1h"
    assert stats["matched_count"] == 2
    assert stats["unmatched_count"] == 0
    assert "逾期完成_1h" not in processor.field_errors
    assert "_" not in processor.root_translations
    assert processor.root_translations["1h"] == "1h"


def test_llm_post_retries_timeout_then_succeeds():
    processor = FieldProcessor("key", "https://example.com", "test-model")
    calls = []

    def fake_post(*args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise requests.exceptions.ReadTimeout("read timeout=60")
        return FakeResponse(200)

    with patch("app.processors.field_processor.requests.post", side_effect=fake_post),          patch("app.processors.field_processor.time.sleep", return_value=None):
        response = processor._post_llm({"model": "test-model", "messages": []}, timeout=60)

    assert response.status_code == 200
    assert len(calls) == 2


def test_llm_post_does_not_retry_non_retryable_status():
    processor = FieldProcessor("key", "https://example.com", "test-model")

    with patch("app.processors.field_processor.requests.post", return_value=FakeResponse(401)) as post_mock,          patch("app.processors.field_processor.time.sleep", return_value=None):
        response = processor._post_llm({"model": "test-model", "messages": []}, timeout=60)

    assert response.status_code == 401
    assert post_mock.call_count == 1
