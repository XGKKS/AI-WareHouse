#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from concurrent.futures import ThreadPoolExecutor

from app import main


def test_concurrent_history_saves_keep_all_records(tmp_path, monkeypatch):
    history_file = tmp_path / "ddl_history.json"
    monkeypatch.setattr(main, "HISTORY_FILE", str(history_file))

    def save(index):
        main.save_ddl_history({
            "type": "batch",
            "tables_count": 1,
            "success_count": 1,
            "ddl": f"CREATE TABLE t_{index}(id int);",
            "description": f"task-{index}",
            "db_type": "mysql",
            "root_match_priority": "abbr",
            "operator_name": f"user-{index}",
        })

    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(save, range(4)))

    with open(history_file, "r", encoding="utf-8") as f:
        history = json.load(f)

    assert len(history) == 4
    assert {item["description"] for item in history} == {f"task-{index}" for index in range(4)}
    assert {item["operator_name"] for item in history} == {f"user-{index}" for index in range(4)}


def test_history_update_and_delete_are_serialized(tmp_path, monkeypatch):
    history_file = tmp_path / "ddl_history.json"
    monkeypatch.setattr(main, "HISTORY_FILE", str(history_file))

    for index in range(4):
        main.save_ddl_history({
            "type": "batch",
            "tables_count": 1,
            "success_count": 1,
            "ddl": f"CREATE TABLE t_{index}(id int);",
            "description": f"task-{index}",
            "db_type": "mysql",
            "root_match_priority": "abbr",
        })

    history = main.get_ddl_history(4)
    target_id = history[0]["id"]
    delete_id = history[-1]["id"]

    def update_target():
        return main.update_ddl_history_execution(target_id, {
            "status": "success",
            "time": "2026-07-05T12:00:00",
            "connection_name": "shared-db",
            "message": "ok",
            "executed_count": 2,
        })

    def delete_target():
        return main.delete_ddl_history(delete_id)

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert all(executor.map(lambda fn: fn(), [update_target, delete_target]))

    with open(history_file, "r", encoding="utf-8") as f:
        latest = json.load(f)

    assert len(latest) == 3
    assert delete_id not in {item["id"] for item in latest}
    updated = next(item for item in latest if item["id"] == target_id)
    assert updated["execute_status"] == "success"
    assert updated["connection_name"] == "shared-db"


def test_task_workers_are_capped():
    assert main.resolve_task_workers(10) == main.MAX_TASK_WORKERS
    assert main.resolve_task_workers(0) == 1
    assert main.resolve_task_workers("2") == 2
