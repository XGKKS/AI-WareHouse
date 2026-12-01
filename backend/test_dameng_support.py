#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
from types import SimpleNamespace

from app.config.db_examples import get_db_example
from app.models import DbConnectionRequest, GenerateDDLRequest, LLMConfig, TextGenerateTaskRequest, TextInput
from app.native_db_executor import _connect
from app.processors.field_processor import FieldProcessor
from app.sql_case import apply_ddl_identifier_case
from app.validators.ddl_validator import DDLValidator


def test_dameng_db_example_uses_schema_table_and_comment_on():
    example = get_db_example("dm", "abbr")

    assert "DIM.ORDER_INFO" in example["example"]
    assert "COMMENT ON TABLE DIM.ORDER_INFO" in example["example"]
    assert "COMMENT ON COLUMN DIM.ORDER_INFO.ORD_ID" in example["example"]


def test_dameng_ddl_generation_uses_dm_compatible_syntax():
    processor = FieldProcessor(
        api_key="test",
        api_url="http://localhost",
        model="test",
        word_roots=[],
        root_match_priority="full",
    )
    processor.translate_table_name = lambda chinese_table_name, layer="", theme_prefix="": "prd_item"

    ddl = processor.generate_ddl_for_table(
        "商品表",
        {
            "layer": "dim",
            "fields": [
                {"name": "商品ID", "type": "BIGINT"},
                {"name": "商品名称", "type": "VARCHAR(128)"},
                {"name": "创建时间", "type": "DATETIME"},
            ],
        },
        {
            "商品ID": ("item_id", "BIGINT"),
            "商品名称": ("item_name", "VARCHAR(128)"),
            "创建时间": ("create_time", "DATETIME"),
        },
        db_type="dm",
    )

    assert 'CREATE TABLE "DIM"."PRD_ITEM"' in ddl
    assert '"ITEM_ID" NUMBER(19)' in ddl
    assert '"ITEM_NAME" VARCHAR2(128)' in ddl
    assert '"CREATE_TIME" TIMESTAMP' in ddl
    assert 'COMMENT ON TABLE "DIM"."PRD_ITEM" IS' in ddl
    assert 'COMMENT ON COLUMN "DIM"."PRD_ITEM"."ITEM_ID" IS' in ddl


def test_dameng_ddl_generation_can_force_lowercase_identifiers():
    processor = FieldProcessor(
        api_key="test",
        api_url="http://localhost",
        model="test",
        word_roots=[],
        root_match_priority="full",
        identifier_case="lower",
    )
    processor.translate_table_name = lambda chinese_table_name, layer="", theme_prefix="": "prd_item"

    ddl = processor.generate_ddl_for_table(
        "商品表",
        {
            "layer": "dim",
            "fields": [
                {"name": "商品ID", "type": "BIGINT"},
                {"name": "创建时间", "type": "DATETIME"},
            ],
        },
        {
            "商品ID": ("item_id", "BIGINT"),
            "创建时间": ("create_time", "DATETIME"),
        },
        db_type="dm",
    )

    assert 'create table "dim"."prd_item"' in ddl
    assert '"item_id" number(19)' in ddl
    assert '"create_time" timestamp' in ddl
    assert 'comment on column "dim"."prd_item"."item_id" is' in ddl
    assert "'商品表'" in ddl


def test_sql_case_fallback_preserves_comment_literals():
    ddl = '''CREATE TABLE "Dim"."Prd_Item" (
    "Item_ID" NUMBER(19)
);
COMMENT ON TABLE "Dim"."Prd_Item" IS '商品Mixed表';'''

    normalized = apply_ddl_identifier_case(ddl, "lower")

    assert 'create table "dim"."prd_item"' in normalized
    assert '"item_id" number(19)' in normalized
    assert "'商品Mixed表'" in normalized


def test_dameng_schema_table_can_be_parsed_by_validator():
    validator = DDLValidator(word_roots=[])
    ddl = '''CREATE TABLE "DIM"."PRD_ITEM" (
    "ITEM_ID" NUMBER(19),
    "ITEM_NAME" VARCHAR2(128)
);
COMMENT ON TABLE "DIM"."PRD_ITEM" IS '商品表';'''

    tables = validator.parse_ddl(ddl, "dm")

    assert tables[0]["name"] == "DIM.PRD_ITEM"
    assert [column["name"] for column in tables[0]["columns"]] == ["ITEM_ID", "ITEM_NAME"]


def test_dameng_models_accept_db_type():
    llm_config = LLMConfig(api_key="key", api_url="https://example.com", model="test")

    GenerateDDLRequest(
        llm_config=llm_config,
        word_roots_input=TextInput(type="text", content=""),
        standards_input=TextInput(type="text", content=""),
        description="建表",
        db_type="dm",
    )
    TextGenerateTaskRequest(
        llm_config=llm_config,
        description="建表",
        db_type="dm",
        identifier_case="lower",
    )
    DbConnectionRequest(
        name="dm",
        db_type="dm",
        host="127.0.0.1",
        port=5236,
        database="DAMENG",
        username="SYSDBA",
        password="SYSDBA",
    )


def test_dameng_native_connection_uses_dmpython(monkeypatch):
    captured = {}

    def fake_connect(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(close=lambda: None)

    monkeypatch.setitem(sys.modules, "dmPython", SimpleNamespace(connect=fake_connect))

    conn = _connect({
        "db_type": "dm",
        "host": "127.0.0.1",
        "port": 5236,
        "database": "DAMENG",
        "username": "SYSDBA",
        "password": "SYSDBA",
    })

    assert conn is not None
    assert captured == {
        "user": "SYSDBA",
        "password": "SYSDBA",
        "server": "127.0.0.1",
        "port": 5236,
    }
