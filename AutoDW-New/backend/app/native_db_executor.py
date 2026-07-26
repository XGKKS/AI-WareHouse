"""Compatibility exports for the native database adapter."""

from app.infrastructure.database.native_ddl_executor import (
    _connect,
    execute_native_ddl,
    split_sql_statements,
    test_native_connection,
    validate_ddl_statements,
)

__all__ = [
    "_connect",
    "execute_native_ddl",
    "split_sql_statements",
    "test_native_connection",
    "validate_ddl_statements",
]
