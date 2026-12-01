#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from app.processors.field_processor import FieldProcessor


def test_table_name_llm_retries_when_first_candidate_is_invalid(monkeypatch):
    processor = FieldProcessor(
        "test-key",
        "http://llm.example/v1",
        "test-model",
        word_roots=[
            {"chinese_name": "商品", "full_root": "product", "abbr_root": "prod"},
            {"chinese_name": "计划", "full_root": "plan", "abbr_root": "plan"},
        ],
        root_match_priority="abbr",
    )

    responses = iter([
        "CREATE TABLE dim_tbl",
        "CREATE TABLE dim_prod_plan",
    ])

    class Response:
        status_code = 200
        encoding = "utf-8"

        def __init__(self, content):
            self._content = content

        def json(self):
            return {"choices": [{"message": {"content": self._content}}]}

    monkeypatch.setattr(
        processor,
        "_post_llm",
        lambda payload, timeout: Response(next(responses)),
    )

    assert processor.generate_table_name("商品计划表", "mysql", "enable llm", "dim") == "prod_plan"
