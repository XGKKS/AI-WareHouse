"""Compatibility exports for legacy imports.

New code must import request and response types from app.schemas.requests.
"""

from app.schemas.requests import (
    DbConnectionRequest,
    ExecuteDDLRequest,
    GenerateDDLRequest,
    GenerateDDLResponse,
    GovernanceRequest,
    LLMConfig,
    TestConnectionRequest,
    TestConnectionResponse,
    TextGenerateTaskRequest,
    TextInput,
    WordRootItem,
    WordRootsResponse,
)

__all__ = [
    "DbConnectionRequest",
    "ExecuteDDLRequest",
    "GenerateDDLRequest",
    "GenerateDDLResponse",
    "GovernanceRequest",
    "LLMConfig",
    "TestConnectionRequest",
    "TestConnectionResponse",
    "TextGenerateTaskRequest",
    "TextInput",
    "WordRootItem",
    "WordRootsResponse",
]
