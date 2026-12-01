import asyncio
import base64
import csv
import hashlib
import io
import json
import re
import os
import logging
import traceback
import uuid
import threading
from functools import partial
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from fastapi import FastAPI, UploadFile, File, HTTPException, Body, Form, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import requests
import openpyxl
from docx import Document
cache_lock = threading.Lock()
roots_lock = threading.Lock()
history_lock = threading.Lock()
db_connections_lock = threading.RLock()

import sys
import os
# 添加父目录到路径，支持绝对导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models import (
    GenerateDDLRequest,
    GenerateDDLResponse,
    TextGenerateTaskRequest,
    WordRootsResponse,
    WordRootItem,
    GovernanceRequest,
    DbConnectionRequest,
    ExecuteDDLRequest
)
from app.field_type_resolver import get_excel_field_type, resolve_field_type
from app.native_db_executor import execute_native_ddl, test_native_connection

from app.validators.ddl_validator import DDLValidator
from app.config.db_examples import get_db_example
from app.root_governance import (
    load_standard_roots,
    normalize_standard_root_record,
    save_standard_roots,
    load_historical_roots,
    save_historical_roots,
    load_effective_historical_roots,
    save_effective_historical_roots,
    add_to_historical_roots,
    format_standard_roots_for_prompt,
    migrate_from_legacy,
    build_governance_prompt,
    build_governance_merge_prompt,
    chunk_roots_for_governance,
    dedupe_governed_roots,
    GOVERNANCE_CHUNK_SIZE,
    GOVERNANCE_MERGE_CHUNK_SIZE,
    prepare_historical_roots_for_governance,
    filter_historical_roots_against_standard,
    apply_governance_result,
    enrich_standard_roots_with_historical_types,
    BUSINESS_DOMAINS,
)

from app.root_policy import (
    DEFAULT_ABBR_MAX_LEN,
    get_root_constraints,
    get_root_reuse_principle,
    infer_theme_prefix,
    render_theme_prefix_guide,
    resolve_abbr_max_len,
)
from app.prompt_segments import (
    load_prompt_segments,
    load_prompt_segments_response,
    render_prompt_segment,
    reset_prompt_segment,
    reset_prompt_segments,
    save_prompt_segment,
    save_prompt_segments,
)
from app.sql_case import apply_ddl_identifier_case, build_identifier_case_prompt, normalize_identifier_case_mode
from app.api.custom_prompt import build_router as build_custom_prompt_router
from app.application.custom_prompt_service import CustomPromptService
from app.repositories.custom_prompt_repository import CustomPromptRepository
from app.api.prompt_segments import build_router as build_prompt_segments_router
from app.application.prompt_segment_service import PromptSegmentService
from app.application.task_runtime import TaskRuntimeStore
from app.api.generation_tasks import build_router as build_generation_task_router
from app.api.task_progress import build_router as build_task_progress_router
from app.application.generation_task_service import GenerationTaskService
from app.application.generation_input_service import GenerationInputDependencies, GenerationInputService
from app.application.generation_result_service import GenerationResultDependencies, GenerationResultService
from app.application.field_generation_service import FieldGenerationService
from app.application.unified_validation_service import UnifiedValidationDependencies, UnifiedValidationService
from app.application.structured_ddl_workflow import StructuredDdlWorkflow
from app.application.db_connection_service import DbConnectionService
from app.application.ddl_history_service import DdlHistoryService
from app.api.ddl_history import build_router as build_ddl_history_router
from app.api.db_connections import build_router as build_db_connections_router
from app.repositories.ddl_history_repository import DdlHistoryRepository
from app.repositories.db_connection_repository import DbConnectionRepository
from app.repositories.db_secret_repository import DbSecretRepository
from app.application.db_password_service import DbPasswordService
from app.application.standards_service import StandardsService
from app.api.standards import build_router as build_standards_router
from app.application.root_catalog_service import RootCatalogService
from app.api.root_catalog import build_router as build_root_catalog_router
from app.application.governance_service import GovernanceService
from app.application.governance_input_service import GovernanceInputService
from app.application.governance_llm_service import GovernanceLlmService
from app.application.governance_progress_service import GovernanceProgressStore
from app.application.governance_event_logger import GovernanceEventLogger
from app.application.governance_runner import GovernanceRunner
from app.api.governance import build_router as build_governance_router
from app.repositories.standards_repository import StandardsRepository
from app.application.llm_connection_service import LlmConnectionService
from app.api.llm_connection import build_router as build_llm_connection_router
from app.application.file_parse_service import FileParseService
from app.api.file_parse import build_router as build_file_parse_router
from app.application.workspace_template_service import WorkspaceTemplateService
from app.api.workspace_templates import build_router as build_workspace_templates_router
from app.repositories.log_repository import LogRepository
from app.application.log_service import LogService
from app.api.logs import build_router as build_logs_router
from app.application.llm_http import build_llm_url, is_deepseek_native_api, add_deepseek_thinking_body
from app.application.llm_client import LlmClient, extract_llm_content
from app.application.single_table_prompt_builder import SingleTablePromptBuilder
from app.application.single_table_generation_service import SingleTableGenerationService
from app.domain.naming.root_selection import (
    MAX_ROOTS_PER_REQUEST,
    COMMON_ROOTS_COUNT,
    RootSelectionService,
    classify_roots_by_domain as select_classify_roots_by_domain,
    identify_target_domains as select_identify_target_domains,
    extract_keywords_from_description as select_extract_keywords_from_description,
    filter_roots_by_keywords as select_filter_roots_by_keywords,
    get_common_roots as select_get_common_roots,
)

app = FastAPI(title="数仓建表 AI 助手")
governance_progress = GovernanceProgressStore()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error(f"请求验证失败: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "code": 1,
            "message": f"数据验证失败: {str(exc.errors())}",
            "details": exc.errors()
        },
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if getattr(sys, 'frozen', False):
    BASE_DIR = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, f"app_{datetime.now().strftime('%Y%m%d')}.log")

os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
governance_event_logger = GovernanceEventLogger(logger)

WORD_ROOTS_FILE = os.path.join(BASE_DIR, "word_roots.json")
STANDARDS_FILE = os.path.join(BASE_DIR, "dev_standards.json")
STANDARDS_DIR = os.path.join(BASE_DIR, "standards")
HISTORY_FILE = os.path.join(BASE_DIR, "ddl_history.json")
DB_CONNECTIONS_FILE = os.path.join(BASE_DIR, "db_connections.json")
DB_SECRET_KEY_FILE = os.path.join(BASE_DIR, "db_secret.key")
CUSTOM_PROMPT_FILE = os.path.join(BASE_DIR, "custom_prompt.txt")
BUILTIN_DIR = os.path.join(BASE_DIR, "builtin")
BUILTIN_PROMPT_FILE = os.path.join(BUILTIN_DIR, "default_prompt.txt")
BUILTIN_STANDARDS_FILE = os.path.join(BUILTIN_DIR, "default_standards.md")
MAX_TASK_WORKERS = 3
executor = ThreadPoolExecutor(max_workers=MAX_TASK_WORKERS)

task_runtime = TaskRuntimeStore()
# Compatibility aliases for legacy tests. New production code uses task_runtime.
progress_store = task_runtime.progress_store
task_results = task_runtime.results
task_validation_flags = task_runtime.validation_flags
system_prompt_cache = None
batch_cache = task_runtime.batch_cache
task_cancel_flags = task_runtime.cancel_flags


class BatchTaskCancelledError(RuntimeError):
    """Raised when a running batch/text task is cancelled."""


def is_task_cancelled(task_id: Optional[str]) -> bool:
    return task_runtime.is_cancelled(task_id)


def ensure_task_not_cancelled(task_id: Optional[str]):
    if is_task_cancelled(task_id):
        raise BatchTaskCancelledError("任务已终止")


def cleanup_task_runtime(task_id: Optional[str], clear_result: bool = False):
    if not task_id:
        return
    task_runtime.cleanup(task_id, clear_result=clear_result)


def normalize_operator_name(operator_name: Optional[str]) -> str:
    return str(operator_name or "").strip()[:40]


def resolve_task_workers(max_workers: Optional[int]) -> int:
    try:
        value = int(max_workers)
    except (TypeError, ValueError):
        value = MAX_TASK_WORKERS
    return max(1, min(MAX_TASK_WORKERS, value))


def resolve_background_task_id(*args) -> Optional[str]:
    if not args:
        return None
    first_arg = args[0]
    if isinstance(first_arg, str):
        return first_arg
    return getattr(first_arg, "task_id", None)


def mark_task_failed(task_id: str, message: str, errors: Optional[List[str]] = None,
                     elapsed_time: Optional[float] = None, stage: str = "❌ 任务失败"):
    payload = {
        "code": 1,
        "message": message,
    }
    if elapsed_time is not None:
        payload["elapsed_time"] = elapsed_time
    if errors is not None:
        payload["errors"] = errors
    task_runtime.set_result(task_id, payload)
    update_progress(task_id, 8, 8, stage=stage)


def mark_task_cancelled(task_id: str, stage: str = "⛔ 任务已终止"):
    task_runtime.set_result(task_id, {
        "code": 1,
        "message": "任务已终止",
        "cancelled": True
    })
    update_progress(task_id, 8, 8, stage=stage)

def update_progress(task_id, current, total, table_name=None, stage=None, matched_count=None,
                    unmatched_count=None, total_fields=None, enable_validation=None,
                    field_progress=None, source_label=None):
    """
    更新任务进度
    
    Args:
        task_id: 任务ID
        current: 当前步骤编号（1-8）
        total: 总步骤数（7或8）
        table_name: 当前处理的表名
        stage: 当前阶段的描述
        matched_count: 已匹配的标准词根数量
        unmatched_count: 未匹配的字段数量
        total_fields: 总字段数量
        enable_validation: 是否启用最终校验
    """
    if stage is None and isinstance(table_name, str):
        stage_prefixes = ("✅", "🔍", "🔧", "⚠", "❌")
        stage_markers = (
            "字段级处理完成",
            "统一校验",
            "统一修正",
            "修正失败",
            "校验失败",
            "完成建表",
            "组装DDL",
            "jieba分词",
            "标准词根匹配",
            "生成字段名",
            "生成字段英文名",
        )
        if table_name.startswith(stage_prefixes) or any(marker in table_name for marker in stage_markers):
            stage = table_name
            table_name = None

    if enable_validation is None:
        enable_validation = task_runtime.validation_enabled(task_id)

    existing_data = task_runtime.get_progress(task_id) or {}
    step1_title = source_label or existing_data.get('source_label') or "解析Excel"

    milestones = [
        {
            "step": 1,
            "title": step1_title,
            "icon": "[1/8]",
            "status": "completed" if current >= 1 else "pending"
        },
        {
            "step": 2,
            "title": "字段分组",
            "icon": "[2/8]",
            "status": "completed" if current >= 2 else "pending"
        },
        {
            "step": 3,
            "title": "jieba分词",
            "icon": "[3/8]",
            "status": "active" if current == 3 else ("completed" if current > 3 else "pending"),
            "sub_progress": None
        },
        {
            "step": 4,
            "title": "标准词根匹配",
            "icon": "[4/8]",
            "status": "active" if current == 4 else ("completed" if current > 4 else "pending"),
            "sub_progress": None
        },
        {
            "step": 5,
            "title": "生成字段名",
            "icon": "[5/8]",
            "status": "active" if current == 5 else ("completed" if current > 5 else "pending"),
            "sub_progress": None
        },
        {
            "step": 6,
            "title": "组装DDL",
            "icon": "[6/8]",
            "status": "active" if current == 6 else ("completed" if current > 6 else "pending"),
            "sub_progress": None
        },
        {
            "step": 7,
            "title": "最终校验",
            "icon": "[7/8]",
            "status": "active" if current == 7 else ("completed" if current > 7 else "pending"),
            "optional": not enable_validation,  # 标记为可选步骤
            "sub_progress": None
        },
        {
            "step": 8,
            "title": "完成建表",
            "icon": "[8/8]",
            "status": "completed" if current >= 8 else "pending"
        }
    ]
    
    # 处理子进度
    if stage:
        if "分词：" in stage or "jieba分词" in stage:
            for m in milestones:
                if m["step"] == 3:
                    m["sub_progress"] = stage.split("[")[-1].replace("]", "") if "[" in stage else stage
        elif "标准词根匹配" in stage or "词根匹配" in stage:
            for m in milestones:
                if m["step"] == 4:
                    m["sub_progress"] = stage.split("[")[-1].replace("]", "") if "[" in stage else stage
        elif "生成字段英文名" in stage or "生成字段名" in stage:
            for m in milestones:
                if m["step"] == 5:
                    m["sub_progress"] = stage.split("[")[-1].replace("]", "") if "[" in stage else stage
        elif "组装DDL" in stage:
            for m in milestones:
                if m["step"] == 6:
                    m["sub_progress"] = stage.split("[")[-1].replace("]", "")
        elif "校验" in stage or "修正" in stage:
            for m in milestones:
                if m["step"] == 7:
                    m["sub_progress"] = stage
    
    progress_data = {
        'current': current,
        'total': total,
        'table_name': table_name,
        'stage': stage,
        'milestones': milestones,
        'overall_progress': int((current / total) * 100)
    }
    if source_label:
        progress_data['source_label'] = source_label
    elif 'source_label' in existing_data:
        progress_data['source_label'] = existing_data['source_label']
    
    # 从现有数据中保留统计信息，除非明确提供了新值
    if matched_count is not None:
        progress_data['matched_count'] = matched_count
        logger.info(f"【进度更新】任务 {task_id} 保存匹配统计: matched_count={matched_count}")
    elif 'matched_count' in existing_data:
        progress_data['matched_count'] = existing_data['matched_count']
        
    if unmatched_count is not None:
        progress_data['unmatched_count'] = unmatched_count
        logger.info(f"【进度更新】任务 {task_id} 保存匹配统计: unmatched_count={unmatched_count}")
    elif 'unmatched_count' in existing_data:
        progress_data['unmatched_count'] = existing_data['unmatched_count']
        
    if total_fields is not None:
        progress_data['total_fields'] = total_fields
        logger.info(f"【进度更新】任务 {task_id} 保存匹配统计: total_fields={total_fields}")
    elif 'total_fields' in existing_data:
        progress_data['total_fields'] = existing_data['total_fields']

    if field_progress is not None:
        progress_data['field_progress'] = field_progress
        logger.info(f"【进度更新】任务 {task_id} 字段生成进度: {field_progress}")
    elif 'field_progress' in existing_data:
        progress_data['field_progress'] = existing_data['field_progress']
    
    task_runtime.set_progress(task_id, progress_data)


def submit_background_task(fn, *args):
    future = asyncio.get_event_loop().run_in_executor(executor, fn, *args)

    def _finalize(completed_future):
        try:
            completed_future.result()
        except BatchTaskCancelledError:
            logger.info("后台任务被终止")
        except Exception as exc:
            task_id = resolve_background_task_id(*args)
            logger.exception("后台任务异常退出: %s", exc)
            if task_id:
                mark_task_failed(task_id, f"任务执行异常: {str(exc)}", stage="❌ 任务异常退出")

    future.add_done_callback(_finalize)
    return future

DEFAULT_STANDARDS_CONTENT = """## 数仓开发规范（内置默认规范）

### 一、词根原则

#### 规则1：一词一根原则（核心）
同一个中文业务概念，在全局范围内**只能对应一个英文词根**，严禁出现同义词根混用。

**示例**：
- 「安全」→ `safety`（全局唯一），禁用 `safe`、`security`（除非指机密性）
- 「修改」→ `modify`，禁用 `update`、`edit`（除非指界面编辑）
- 「创建」→ `create`，禁用 `build`、`make`、`generate`
- 「部门」→ `dept`（全局唯一），禁用 `department`、`dep`

#### 规则2：词根规范性与唯一性
- **严禁** `_attr`、`biz_attr`、`fld_`、`tbl_` 等无意义占位符
- **严禁**中文字段名，所有字段必须使用英文词根组合
- **同表唯一**：每张表内的字段英文名必须绝对唯一，禁止重复
- **全局唯一**：同一词根在整个数据仓库中含义保持一致

#### 规则3：词根形式服从前台模式
- 词根库同时维护 `full_root` 和 `abbr_root`，但实际建表只能使用当前请求选择的模式。
- 当前为“优先全称”时，只能使用 `full_root`，不得混用 `abbr_root`。
- 当前为“优先缩写”时，只能使用 `abbr_root`，且每个缩写词根长度不得超过当前配置的上限。
- 未命中词根库的新概念，也必须按当前模式生成命名用词根。

#### 规则4：词根库维护
- `full_root` 使用完整英文词根，`abbr_root` 使用不超过当前配置上限的缩写词根。
- 不在规范中指定业务词根映射，实际映射以用户词根库为准。

### 二、标准字段原则

#### 规则1：标准字段命名规则
**普通字段命名**：`词根1_词根2_..._词根N_基础词根`
- 最后一个词根为基础词根
- 词根数量控制在2-4个之间，标准字段总长度禁止超过60

### 三、表命名规范

#### 规则1：表名分层前缀
- `ods_` - 原始数据层
- `dim_` - 维度层
- `dwd_` - 明细事实层
- `dws_` - 汇总事实层
- `ads_` - 应用层

#### 规则2：表名命名格式
`分层前缀_业务域_表名`
**示例**：`dwd_order_detail`、`dim_product_info`

### 四、字段类型规范

| 基础词根 | 适用场景 | 推荐类型 |
|---------|---------|---------|
| `id` | ID/唯一标识 | VARCHAR(64) |
| `name` | 名称 | VARCHAR(128) |
| `code` | 编码 | VARCHAR(64) |
| `num` | 数量 | INT/BIGINT |
| `amt` | 金额 | DECIMAL(18,2) |
| `date` | 日期 | DATE |
| `time` | 时间 | DATETIME |
| `flag` | 标志位 | TINYINT(1) |
| `desc` | 描述 | VARCHAR(512) |

### 五、约束规范
- 外键约束根据业务需求定义
- 字段非空约束根据业务规则定义

### 六、注释规范
- 所有表必须添加表注释 COMMENT
- 所有字段必须添加字段注释 COMMENT
- 注释使用中文，简洁明了

### 七、索引规范
- 根据查询需求合理创建索引
- 避免过度索引影响写入性能
- 复合索引遵循最左前缀原则"""

USER_PROMPT_TEMPLATE = """你是一位数据仓库专家。请根据以下参考信息生成 DDL，不要有思考和任何解释过程：

【建表需求】
{description}

{industry_context_block}

【词根参考】
{word_roots_content}

【数据库类型】
{db_type}
{db_example}

【开发规范】
{standards_content}

{root_constraints}

要求：
1. 严格按照建表需求创建表，确保所有字段都被正确创建。
2. 字段命名必须符合【词根命名规则】。
3. 严格遵循开发规范（表名，字段名等）。
4. 只输出 CREATE TABLE 和 COMMENT 语句，不要解释和思考过程。
5. 严格按照【数据库类型】中的格式生成DDL，包括表名格式和注释语法。
6. 表名分层前缀与 schema 映射：ods -> ods, dim -> dim, dwd -> dwd, dws -> dws, ads -> ads, input -> input
7. {root_reuse_principle}
8. 【新词根扩展】如果已保存的词根中检索不到要建表的字段，请按当前词根模式生成命名用词根，并在 SQL 输出结束后，单独一行按以下格式补全词根库信息：【新词根】词根全称(例如：create_time):词根缩写(例如：crt_tm):中文名称:推荐字段类型"""

TABLE_NAME_PROMPT = """
【任务】根据以下信息生成符合规范的英文表名，不要有思考和任何解释过程

【中文表名】{chinese_table_name}

{industry_context_block}

【开发规范】
{standards_content}

【数据库类型】{db_type}

【表名格式要求】{table_format}

【输出格式】
请只输出英文表名，不要包含任何解释或额外内容。

【输出示例】
{table_name_example}
"""

NEW_ROOTS_OUTPUT_INSTRUCTION = """

【新词根返回格式】
如发现新词根，必须在 SQL 输出结束后单独输出，每行一个，格式固定为：
【新词根】词根全称:词根缩写:中文名称:推荐字段类型
不要输出“词根全称”“词根缩写”“中文名称”“推荐字段类型”等字段标签。
示例：【新词根】create_time:crt_tm:创建时间:DATETIME
"""


def append_new_roots_instruction(prompt: str) -> str:
    if '【新词根返回格式】' in prompt:
        return prompt
    return f"{prompt}{NEW_ROOTS_OUTPUT_INSTRUCTION}"


def append_root_mode_constraints(prompt: str, root_constraints: str, root_reuse_principle: str) -> str:
    """Ensure old custom prompts cannot bypass the selected root mode."""
    if root_constraints in prompt and root_reuse_principle in prompt:
        return prompt
    return f"""{prompt}

【当前词根模式强制约束】
{root_constraints}
{root_reuse_principle}
"""


def normalize_industry_context(industry_context: Optional[str]) -> str:
    return str(industry_context or "").strip()


def build_industry_context_block(industry_context: Optional[str]) -> str:
    normalized = normalize_industry_context(industry_context)
    if not normalized:
        return ""
    return f"【行业背景】\n{normalized}"


def merge_standards_with_industry(standards_content: str, industry_context: Optional[str]) -> str:
    normalized = normalize_industry_context(industry_context)
    standards_text = str(standards_content or "").strip()
    if not normalized:
        return standards_text
    industry_block = f"## 行业背景\n{normalized}"
    if industry_block in standards_text:
        return standards_text
    if not standards_text:
        return industry_block
    return f"{standards_text}\n\n{industry_block}"


def get_system_prompt() -> str:
    global system_prompt_cache
    if system_prompt_cache is not None:
        return system_prompt_cache
    
    standards = load_standards()
    content = standards.get('content', '')
    
    if not content:
        system_prompt_cache = "你是一位数据仓库专家，请根据用户的建表需求生成符合规范的DDL语句，不要有思考和任何解释过程。"
    else:
        system_prompt_cache = f"""你是一位数据仓库专家，必须严格遵循以下开发规范：

{content}

请根据用户的建表需求，使用规范中的词根和命名规则生成正确的DDL语句，不要有思考和任何解释过程。"""
    
    logger.info(f"System Prompt缓存已初始化，长度: {len(system_prompt_cache)}")
    return system_prompt_cache

def refresh_system_prompt_cache():
    global system_prompt_cache
    system_prompt_cache = None
    logger.info("System Prompt缓存已刷新")


def get_standards_repository() -> StandardsRepository:
    return StandardsRepository(Path(STANDARDS_FILE), Path(STANDARDS_DIR))


def load_legacy_default_standard() -> dict:
    try:
        return get_standards_repository().load_legacy_default() or {}
    except Exception as e:
        logger.error(f"读取历史默认规范失败: {e}")
        return {}


def load_all_standards() -> list:
    logger.info(f"加载所有规范文件")
    standards = get_standards_repository().list_all(DEFAULT_STANDARDS_CONTENT)
    logger.info(f"共加载 {len(standards)} 个规范")
    return standards


def save_standard_by_id(standard_id: str, content: str, name: str = None, is_active: bool = False):
    logger.info(f"保存规范: {standard_id}")
    try:
        get_standards_repository().save(standard_id, content, name, is_active)
        logger.info(f"规范 {standard_id} 保存成功")
        refresh_system_prompt_cache()
        return True
    except Exception as e:
        logger.error(f"保存规范失败: {e}")
        return False


def delete_standard_by_id(standard_id: str) -> bool:
    logger.info(f"删除规范: {standard_id}")
    try:
        deleted = get_standards_repository().delete(standard_id)
        if deleted:
            refresh_system_prompt_cache()
        return deleted
    except Exception as e:
        logger.error(f"删除规范文件失败: {e}")
        return False


def load_standards() -> dict:
    return get_standards_repository().load_active(DEFAULT_STANDARDS_CONTENT)


def save_standards(content: str):
    logger.info(f"保存规范文件: {STANDARDS_FILE}")
    try:
        get_standards_repository().save("default", content)
        logger.info("规范文件保存成功")
        refresh_system_prompt_cache()
    except Exception as e:
        logger.error(f"保存规范文件失败: {e}")
        raise


def delete_standards(standard_id: str):
    logger.info(f"删除规范: {standard_id}")
    return delete_standard_by_id(standard_id)


def save_ddl_history(ddl_data: dict):
    DdlHistoryRepository(HISTORY_FILE, history_lock, logger).create(ddl_data, normalize_operator_name)


def get_ddl_history(limit: int = 20):
    return DdlHistoryRepository(HISTORY_FILE, history_lock, logger).list(limit)


def delete_ddl_history(record_id: str):
    return DdlHistoryRepository(HISTORY_FILE, history_lock, logger).delete(record_id)


db_password_service = DbPasswordService(DbSecretRepository(DB_SECRET_KEY_FILE))


def encrypt_db_password(password: str) -> str:
    return db_password_service.encrypt(password)


def decrypt_db_password(encrypted_password: str) -> str:
    return db_password_service.decrypt(encrypted_password)


def load_db_connections(include_password: bool = False) -> List[Dict[str, Any]]:
    connections = DbConnectionRepository(DB_CONNECTIONS_FILE, db_connections_lock, logger).load()

    result = []
    for conn in connections:
        item = dict(conn)
        encrypted_password = item.pop("password_encrypted", "")
        item.pop("jdbc_url", None)
        item.pop("driver_class", None)
        item.pop("driver_path", None)
        item["has_password"] = bool(encrypted_password)
        if include_password:
            item["password"] = decrypt_db_password(encrypted_password)
        result.append(item)
    return result


def save_db_connections(connections: List[Dict[str, Any]]):
    DbConnectionRepository(DB_CONNECTIONS_FILE, db_connections_lock, logger).save(connections)


def get_db_connection(connection_id: str, include_password: bool = True) -> Optional[Dict[str, Any]]:
    connections = load_db_connections(include_password=include_password)
    return next((conn for conn in connections if conn.get("id") == connection_id), None)


def upsert_db_connection(data: DbConnectionRequest, connection_id: Optional[str] = None) -> Dict[str, Any]:
    with db_connections_lock:
        stored_connections = DbConnectionRepository(DB_CONNECTIONS_FILE, db_connections_lock, logger).load()
        existing = None
        if connection_id:
            existing = next((conn for conn in stored_connections if conn.get("id") == connection_id), None)
            if not existing:
                raise HTTPException(status_code=404, detail="数据库连接不存在")

        password_encrypted = existing.get("password_encrypted", "") if existing else ""
        if data.password:
            password_encrypted = encrypt_db_password(data.password)
        record = {
            "id": connection_id or str(uuid.uuid4())[:8], "name": data.name, "db_type": data.db_type,
            "host": data.host, "port": data.port, "database": data.database, "username": data.username,
            "password_encrypted": password_encrypted, "updated_at": datetime.now().isoformat(),
        }
        if existing:
            stored_connections[stored_connections.index(existing)] = record
        else:
            record["created_at"] = datetime.now().isoformat()
            stored_connections.insert(0, record)
        save_db_connections(stored_connections)
        public_record = dict(record)
        public_record.pop("password_encrypted", None)
        public_record["has_password"] = bool(password_encrypted)
        return public_record


def update_ddl_history_execution(record_id: str, execution_info: Dict[str, Any]) -> bool:
    return DdlHistoryRepository(HISTORY_FILE, history_lock, logger).update_execution(record_id, execution_info)

requests_session = requests.Session()


set_governance_progress = governance_progress.update
get_governance_progress = governance_progress.get
requests_session.headers.update({'Content-Type': 'application/json'})
requests_session.timeout = 300
requests_session.keep_alive = True
requests_session.proxies = {"http": None, "https": None}
requests_session.trust_env = False


log_governance_event = governance_event_logger.log


def load_word_roots() -> list:
    """Load roots used by DDL generation; never fall back to legacy word_roots.json."""
    try:
        roots = load_standard_roots()
        logger.info(f"加载标准词根文件，共 {len(roots)} 条")
        return roots
    except Exception as e:
        logger.error(f"加载标准词根失败: {e}")
        return []


def load_legacy_word_roots_for_governance() -> list:
    """Load historical roots for governance from the canonical governance source."""
    roots = load_effective_historical_roots()
    logger.info(f"加载治理历史词根，共 {len(roots)} 条")
    return roots
def save_word_roots(roots: list):
    """save to standard_roots"""
    save_standard_roots(roots)
    logger.info(f"saved {len(roots)} standard roots")
def merge_and_save_roots(new_roots: list):
    logger.info(f"合并新词根: {len(new_roots)} 条")
    existing = load_word_roots()

    for root in new_roots:
        chinese_name = root.get('chinese_name')
        if not chinese_name:
            continue

        existing_idx = next((i for i, r in enumerate(existing) if r.get('chinese_name') == chinese_name), None)
        if existing_idx is not None:
            existing[existing_idx] = root
            logger.info(f"覆盖词根: {chinese_name} -> {root.get('full_root')}")
        else:
            existing.append(root)
            logger.info(f"新增词根: {chinese_name} -> {root.get('full_root')}")

    save_word_roots(existing)


def classify_roots_by_domain(roots: list) -> Dict[str, list]:
    domain_map = select_classify_roots_by_domain(roots)
    logger.info(f"词根按业务域分类: {list(domain_map.keys())}")
    return domain_map


def identify_target_domains(description: str, domain_map: Dict[str, list]) -> List[str]:
    matched_domains = select_identify_target_domains(description, domain_map)
    for domain in matched_domains:
        logger.info(f"匹配到业务域: {domain}")
    if not matched_domains:
        logger.info("未识别到特定业务域，将使用所有词根")
    return matched_domains


def extract_keywords_from_description(description: str) -> List[str]:
    expanded_list = select_extract_keywords_from_description(description)
    logger.info(f"从描述中提取关键词: {expanded_list}")
    return expanded_list


def filter_roots_by_keywords(keywords: List[str], roots: list, max_count: int = 50) -> Tuple[List[dict], List[dict]]:
    matched, unmatched = select_filter_roots_by_keywords(keywords, roots, max_count)
    logger.info(f"关键词匹配: {len(matched)} 条，剩余: {len(unmatched)} 条")
    return matched, unmatched


def get_common_roots(roots: list, count: int = 20) -> List[dict]:
    return select_get_common_roots(roots, count)


def format_word_roots_for_prompt(roots: list, priority: str = 'full') -> str:
    """delegate to root_governance"""
    return format_standard_roots_for_prompt(roots, priority)
def parse_word_roots_text(text: str) -> list:
    logger.info("解析文本格式词根")
    roots = []
    for line in text.strip().split('\n'):
        line = line.strip()
        if not line or line.startswith('#') or line.startswith('//'):
            continue

        parts = line.replace('：', ':').split(':')
        if len(parts) >= 1:
            values = [part.strip() for part in parts]
            business_domain = ''
            domain_code = ''
            chinese_name = ''
            full_root = ''
            abbr_root = ''
            recommended_type = ''

            if len(values) >= 6:
                business_domain, domain_code, chinese_name, full_root, abbr_root, recommended_type = values[:6]
            elif len(values) >= 4:
                chinese_name, full_root, abbr_root, recommended_type = values[:4]
            elif len(values) >= 2:
                chinese_name, full_root = values[:2]
                abbr_root = values[2] if len(values) > 2 else ''
                recommended_type = values[3] if len(values) > 3 else ''

            if not chinese_name:
                continue

            roots.append({
                'business_domain': business_domain,
                'domain_code': domain_code,
                'chinese_name': chinese_name,
                'full_root': full_root,
                'abbr_root': abbr_root,
                'recommended_type': recommended_type
            })
    logger.info(f"解析到 {len(roots)} 条词根")
    return roots


def parse_excel_content(file_content: bytes) -> list:
    logger.info("解析Excel文件词根")
    wb = openpyxl.load_workbook(io.BytesIO(file_content))
    roots = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        for row_num, row in enumerate(ws.iter_rows(values_only=True), 1):
            if row_num == 1:
                continue
            if row and len(row) >= 1:
                business_domain = str(row[0]).strip() if len(row) > 0 and row[0] else ''
                domain_code = str(row[1]).strip() if len(row) > 1 and row[1] else ''
                chinese_name = str(row[2]).strip() if len(row) > 2 and row[2] else ''
                full_root = str(row[3]).strip() if len(row) > 3 and row[3] else ''
                abbr_root = str(row[4]).strip() if len(row) > 4 and row[4] else ''
                recommended_type = str(row[5]).strip() if len(row) > 5 and row[5] else ''
                if not chinese_name:
                    continue
                roots.append({
                    'business_domain': business_domain,
                    'domain_code': domain_code,
                    'chinese_name': chinese_name,
                    'full_root': full_root,
                    'abbr_root': abbr_root,
                    'recommended_type': recommended_type
                })
    logger.info(f"Excel解析到 {len(roots)} 条词根")
    return roots


def parse_excel_to_text(file_content: bytes) -> str:
    logger.info("解析Excel文件为文本")
    wb = openpyxl.load_workbook(io.BytesIO(file_content))
    result = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        sheet_content = []
        for row in ws.iter_rows(values_only=True):
            row_text = "\t".join([str(cell) if cell is not None else "" for cell in row])
            if row_text.strip():
                sheet_content.append(row_text)
        if sheet_content:
            result.append(f"【{sheet}】")
            result.extend(sheet_content)
    logger.info(f"Excel解析到 {len(result)} 行文本")
    return "\n".join(result)


def parse_docx_content(file_content: bytes) -> str:
    doc = Document(io.BytesIO(file_content))
    result = []
    for para in doc.paragraphs:
        if para.text.strip():
            result.append(para.text)
    return "\n".join(result)


def parse_csv_content(file_content: bytes) -> str:
    try:
        text = file_content.decode("utf-8")
    except UnicodeDecodeError:
        text = file_content.decode("gbk")
    return text


def parse_csv_roots(file_content: bytes) -> list:
    text = parse_csv_content(file_content)
    reader = csv.reader(io.StringIO(text))
    roots = []
    for row_num, row in enumerate(reader, 1):
        if row_num == 1:
            continue
        values = [str(cell).strip() if cell is not None else '' for cell in row]
        if not any(values):
            continue
        business_domain = values[0] if len(values) > 0 else ''
        domain_code = values[1] if len(values) > 1 else ''
        chinese_name = values[2] if len(values) > 2 else ''
        full_root = values[3] if len(values) > 3 else ''
        abbr_root = values[4] if len(values) > 4 else ''
        recommended_type = values[5] if len(values) > 5 else ''
        if not chinese_name:
            continue
        roots.append({
            'business_domain': business_domain,
            'domain_code': domain_code,
            'chinese_name': chinese_name,
            'full_root': full_root,
            'abbr_root': abbr_root,
            'recommended_type': recommended_type,
        })
    return roots


def filter_and_prepare_roots(description: str, priority: str = 'full') -> Tuple[list, str]:
    return RootSelectionService(load_word_roots, format_word_roots_for_prompt, logger).filter_and_prepare(description, priority)


def _extract_new_roots_from_response_legacy(content: str, existing_roots: list) -> list:
    new_roots = []
    if '【新词根】' not in content:
        return new_roots

    logger.info("检测到【新词根】标记")
    
    existing_chinese = {r.get('chinese_name', '') for r in existing_roots}
    
    lines = content.split('\n')
    in_new_roots_section = False
    new_roots_lines = []
    
    for line in lines:
        if '【新词根】' in line:
            in_new_roots_section = True
            line = line.replace('【新词根】', '').strip()
            if line:
                new_roots_lines.append(line)
        elif in_new_roots_section:
            if line.strip().startswith('【') and '【新词根】' not in line:
                break
            elif line.strip():
                new_roots_lines.append(line.strip())
    
    logger.info(f"找到 {len(new_roots_lines)} 行新词根内容")
    
    for line in new_roots_lines:
        if not line or line.startswith('--'):
            continue
        
        line = line.strip()
        line = line.replace('：', ':').replace('，', ',').replace('（', '(').replace('）', ')')
        
        parts = re.split(r'[:\-–—=,，]', line, maxsplit=3)
        parts = [p.strip() for p in parts if p.strip()]
        
        if len(parts) >= 4:
            full_root = parts[0]
            abbr_root = parts[1]
            chinese_name = parts[2]
            recommended_type = parts[3]
            
            if chinese_name and chinese_name not in existing_chinese:
                new_roots.append({
                    'business_domain': '基础通用',
                    'chinese_name': chinese_name,
                    'full_root': full_root,
                    'abbr_root': abbr_root,
                    'recommended_type': recommended_type
                })
                existing_chinese.add(chinese_name)
                logger.info(f"提取新词根: {chinese_name} -> {full_root} ({abbr_root})")

    logger.info(f"共提取 {len(new_roots)} 个新词根")
    return new_roots


def extract_new_roots_from_response(content: str, existing_roots: list) -> list:
    """Extract roots emitted as: 【新词根】full_root:abbr_root:chinese_name:recommended_type."""
    marker = '【新词根】'
    if marker not in content:
        return []

    logger.info("检测到【新词根】标记")
    existing_chinese = {r.get('chinese_name', '') for r in existing_roots}
    label_aliases = {
        '词根全称', '全称', 'full_root',
        '词根缩写', '缩写', 'abbr_root',
        '中文名称', '中文名', '中文含义', 'chinese_name',
        '推荐字段类型', '推荐类型', '字段类型', 'recommended_type'
    }

    new_roots = []
    collecting = False
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if marker in line:
            collecting = True
            line = line.split(marker, 1)[1].strip()
        elif collecting:
            if line.startswith('【') and marker not in line:
                break
        else:
            continue

        if not line:
            continue

        line = re.sub(r'^(?:--|#|//)\s*', '', line).strip()
        line = re.sub(r'^\s*(?:[-*]|\d+[.)、])\s*', '', line).strip()
        line = line.replace('：', ':').replace('，', ',').replace('（', '(').replace('）', ')')
        parts = re.split(r'[:\-–—,，\s]+', line, maxsplit=7)
        parts = [p.strip() for p in parts if p.strip()]
        parts = [p for p in parts if p not in label_aliases]

        if len(parts) < 4:
            continue

        full_root, abbr_root, chinese_name = parts[:3]
        recommended_type = ":".join(parts[3:])
        if chinese_name and chinese_name not in existing_chinese:
            new_roots.append({
                'business_domain': '基础通用',
                'chinese_name': chinese_name,
                'full_root': full_root,
                'abbr_root': abbr_root,
                'recommended_type': recommended_type
            })
            existing_chinese.add(chinese_name)
            logger.info(f"提取新词根: {chinese_name} -> {full_root} ({abbr_root})")

    logger.info(f"共提取 {len(new_roots)} 个新词根")
    return new_roots


def remove_new_roots_markers(content: str) -> str:
    """从DDL内容中移除【新词根】标记行，只保留CREATE TABLE语句"""
    lines = content.split('\n')
    clean_lines = []
    skip_mode = False
    
    for line in lines:
        if '【新词根】' in line:
            skip_mode = True
            continue
        if skip_mode:
            if line.strip() and not line.startswith('--') and not line.strip().startswith('【'):
                skip_mode = False
            else:
                continue
        if line.strip():
            clean_lines.append(line)
    
    return '\n'.join(clean_lines)


def remove_primary_key_clauses(content: str) -> str:
    """Remove generated primary-key declarations while preserving field definitions."""
    if not content:
        return content

    lines = []
    for line in content.splitlines():
        if re.search(r'^\s*,?\s*PRIMARY\s+KEY\s*\(', line, re.IGNORECASE):
            continue

        cleaned = re.sub(
            r'\s+PRIMARY\s+KEY\b',
            '',
            line,
            flags=re.IGNORECASE,
        )
        lines.append(cleaned)

    return '\n'.join(lines)


def extract_json_array_from_text(text: str) -> list:
    if not text:
        return []

    cleaned = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE).replace("```", "").strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        pass

    start = cleaned.find('[')
    end = cleaned.rfind(']')
    if start == -1 or end == -1 or end <= start:
        return []

    snippet = cleaned[start:end + 1]
    try:
        parsed = json.loads(snippet)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        logger.warning("治理结果 JSON 解析失败")
        return []


def extract_json_object_from_text(text: str) -> dict:
    if not text:
        return {}

    cleaned = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE).replace("```", "").strip()
    if not cleaned:
        return {}

    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        pass

    start = cleaned.find('{')
    end = cleaned.rfind('}')
    if start == -1 or end == -1 or end <= start:
        return {}

    snippet = cleaned[start:end + 1]
    try:
        parsed = json.loads(snippet)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        logger.warning("结构化表定义 JSON 解析失败")
        return {}


def extract_governance_objects_from_text(text: str) -> list:
    if not text:
        return []

    cleaned = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE).replace("```", "").strip()
    if not cleaned:
        return []

    def _extract_from_parsed(parsed_value) -> list:
        if isinstance(parsed_value, dict):
            if "choices" in parsed_value:
                nested_text = extract_llm_content(parsed_value)
                if nested_text:
                    return extract_governance_objects_from_text(nested_text)
            if (
                parsed_value.get("domain_code")
                or parsed_value.get("business_domain")
                or parsed_value.get("chinese_name")
                or parsed_value.get("full_root")
                or parsed_value.get("abbr_root")
            ):
                return [parsed_value]
            return []
        if isinstance(parsed_value, list):
            extracted = []
            for item in parsed_value:
                if isinstance(item, dict):
                    extracted.extend(_extract_from_parsed(item))
            return extracted
        return []

    try:
        parsed = json.loads(cleaned)
        extracted = _extract_from_parsed(parsed)
        if extracted:
            return extracted
    except Exception:
        pass

    objects = []
    decoder = json.JSONDecoder()
    index = 0
    while index < len(cleaned):
        while index < len(cleaned) and cleaned[index] not in '{[':
            index += 1
        if index >= len(cleaned):
            break
        try:
            parsed, end = decoder.raw_decode(cleaned[index:])
        except Exception:
            index += 1
            continue
        objects.extend(_extract_from_parsed(parsed))
        index += max(end, 1)

    return objects


def extract_governance_objects_from_response(response) -> list:
    response_text = ""

    if hasattr(response, "iter_lines"):
        try:
            response.encoding = "utf-8"
        except Exception:
            pass
        streamed_chunks = []
        try:
            for raw_line in response.iter_lines(decode_unicode=True):
                if raw_line is None:
                    continue
                line = str(raw_line).strip()
                if not line:
                    continue
                if line.startswith("data:"):
                    line = line[5:].strip()
                if line == "[DONE]":
                    break
                if line.startswith("{") and line.endswith("}"):
                    try:
                        chunk_obj = json.loads(line)
                        content = extract_llm_content(chunk_obj)
                        if content:
                            streamed_chunks.append(content)
                        continue
                    except Exception:
                        pass
                streamed_chunks.append(line)
        except Exception as e:
            logger.warning("治理流式读取失败，回退到完整响应: %s", e)
        response_text = "\n".join(piece for piece in streamed_chunks if piece)

    if not response_text:
        try:
            response.encoding = "utf-8"
        except Exception:
            pass
        if hasattr(response, "json"):
            try:
                payload = response.json()
                response_text = extract_llm_content(payload)
            except Exception:
                response_text = ""
        if not response_text:
            try:
                response_text = response.text or ""
            except Exception:
                response_text = ""

    return extract_governance_objects_from_text(response_text)


def governance_error_response(detail: str, status_code: int = 500) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "code": 1,
            "message": detail,
            "detail": detail,
        },
    )


def normalize_governed_root(root: dict) -> dict:
    domain_code = str(root.get('domain_code') or 'pub').strip().lower()
    if domain_code not in BUSINESS_DOMAINS:
        domain_code = 'pub'

    business_domain = str(root.get('business_domain') or BUSINESS_DOMAINS.get(domain_code, '通用')).strip()
    chinese_name = str(root.get('chinese_name') or '').strip()
    full_root = str(root.get('full_root') or '').strip()
    abbr_root = str(root.get('abbr_root') or '').strip()
    recommended_type = str(root.get('recommended_type') or '').strip()
    governance_status = str(root.get('governance_status') or 'governed').strip()
    merged_from = root.get('merged_from') if isinstance(root.get('merged_from'), list) else []

    return {
        'domain_code': domain_code,
        'business_domain': business_domain,
        'chinese_name': chinese_name,
        'full_root': full_root,
        'abbr_root': abbr_root,
        'recommended_type': recommended_type,
        'governance_status': governance_status,
        'merged_from': merged_from,
    }


def _run_governance_llm_round_once(
    *,
    phase_label: str,
    api_url: str,
    api_key: str,
    model: str,
    temperature: float,
    prompt: str,
    timeout_seconds: int,
    prompt_kind: str,
    task_id: Optional[str] = None,
    chunk_index: Optional[int] = None,
    total_chunks: Optional[int] = None,
    merge_round: Optional[int] = None,
    item_count: Optional[int] = None,
) -> dict:
    llm_url = build_llm_url(api_url)
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": get_system_prompt()},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 4096,
        "temperature": temperature,
    }
    payload = add_deepseek_thinking_body(api_url, payload)
    prompt_length = len(prompt)
    prompt_lines = prompt.count("\n") + 1 if prompt else 0
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16] if prompt else ""
    payload_length = len(json.dumps(payload, ensure_ascii=False))
    logger.info(
        "%s请求准备: llm_url=%s, model=%s, temperature=%s, timeout=%ss, prompt_kind=%s, prompt_chars=%s, prompt_lines=%s, prompt_hash=%s, payload_chars=%s",
        phase_label,
        llm_url,
        model,
        temperature,
        timeout_seconds,
        prompt_kind,
        prompt_length,
        prompt_lines,
        prompt_hash,
        payload_length,
    )
    log_governance_event(
        "llm_request_prepared",
        task_id=task_id,
        phase=phase_label,
        chunk_index=chunk_index,
        total_chunks=total_chunks,
        merge_round=merge_round,
        prompt_kind=prompt_kind,
        prompt_length=prompt_length,
        prompt_hash=prompt_hash,
        item_count=item_count,
        extra={
            "model": model,
            "timeout_s": timeout_seconds,
            "payload_chars": payload_length,
            "temperature": temperature,
        },
    )
    started_at = datetime.now()
    try:
        response = requests.post(
            llm_url,
            headers=headers,
            json=payload,
            timeout=timeout_seconds,
            stream=True,
        )
        llm_elapsed_ms = int((datetime.now() - started_at).total_seconds() * 1000)
        objects = extract_governance_objects_from_response(response)
        response_text_length = 0
        logger.info(
            "%s上游响应: status=%s, elapsed_ms=%s, response_items=%s",
            phase_label,
            response.status_code,
            llm_elapsed_ms,
            len(objects),
        )
        log_governance_event(
            "llm_response_received",
            task_id=task_id,
            phase=phase_label,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            merge_round=merge_round,
            prompt_kind=prompt_kind,
            prompt_length=prompt_length,
            prompt_hash=prompt_hash,
            item_count=item_count,
            result_count=len(objects),
            elapsed_ms=llm_elapsed_ms,
            extra={"status_code": response.status_code},
        )
        if response.status_code != 200:
            detail = ""
            try:
                detail = response.text[:500] if response.text else ""
            except Exception:
                detail = ""
            logger.error("%s失败: HTTP %s %s", phase_label, response.status_code, detail)
            log_governance_event(
                "llm_http_error",
                task_id=task_id,
                phase=phase_label,
                chunk_index=chunk_index,
                total_chunks=total_chunks,
                merge_round=merge_round,
                prompt_kind=prompt_kind,
                prompt_length=prompt_length,
                prompt_hash=prompt_hash,
                item_count=item_count,
                elapsed_ms=llm_elapsed_ms,
                extra={"status_code": response.status_code, "detail_preview": detail[:120]},
            )
            return {
                "ok": False,
                "message": f"词根治理失败: HTTP {response.status_code}",
                "stage": phase_label,
                "prompt_kind": prompt_kind,
                "prompt_length": prompt_length,
                "llm_elapsed_ms": llm_elapsed_ms,
                "llm_url": llm_url,
            }
        normalized = [
            normalize_governed_root(item)
            for item in objects
            if isinstance(item, dict) and (item.get("full_root") or item.get("abbr_root") or item.get("chinese_name"))
        ]
        if not normalized:
            logger.error("%s返回为空或无法解析为 JSON 数组", phase_label)
            log_governance_event(
                "llm_empty_or_unparsed",
                task_id=task_id,
                phase=phase_label,
                chunk_index=chunk_index,
                total_chunks=total_chunks,
                merge_round=merge_round,
                prompt_kind=prompt_kind,
                prompt_length=prompt_length,
                prompt_hash=prompt_hash,
                item_count=item_count,
                elapsed_ms=llm_elapsed_ms,
            )
            return {
                "ok": False,
                "message": "词根治理失败: 模型返回为空或结果无法解析",
                "stage": phase_label,
                "prompt_kind": prompt_kind,
                "prompt_length": prompt_length,
                "llm_elapsed_ms": llm_elapsed_ms,
                "llm_url": llm_url,
            }

        log_governance_event(
            "llm_round_succeeded",
            task_id=task_id,
            phase=phase_label,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            merge_round=merge_round,
            prompt_kind=prompt_kind,
            prompt_length=prompt_length,
            prompt_hash=prompt_hash,
            item_count=item_count,
            result_count=len(normalized),
            elapsed_ms=llm_elapsed_ms,
        )
        return {
            "ok": True,
            "data": normalized,
            "stage": phase_label,
            "prompt_kind": prompt_kind,
            "prompt_length": prompt_length,
            "prompt_lines": prompt_lines,
            "prompt_hash": prompt_hash,
            "llm_elapsed_ms": llm_elapsed_ms,
            "llm_url": llm_url,
        }
    except requests.exceptions.ReadTimeout as e:
        logger.error(
            "%s超时: %s | model=%s | api_url=%s | llm_url=%s | prompt_chars=%s | prompt_hash=%s",
            phase_label,
            e,
            model,
            api_url,
            llm_url,
            prompt_length,
            prompt_hash,
        )
        log_governance_event(
            "llm_timeout",
            task_id=task_id,
            phase=phase_label,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            merge_round=merge_round,
            prompt_kind=prompt_kind,
            prompt_length=prompt_length,
            prompt_hash=prompt_hash,
            item_count=item_count,
            extra={"error": str(e)},
        )
        return {
            "ok": False,
            "message": "词根治理失败: 上游模型响应超时，请稍后重试或减少词根规模",
            "stage": phase_label,
            "prompt_kind": prompt_kind,
            "prompt_length": prompt_length,
            "llm_url": llm_url,
        }
    except requests.exceptions.RequestException as e:
        logger.error(
            "%s请求异常: %s | model=%s | api_url=%s | llm_url=%s | prompt_chars=%s | prompt_hash=%s",
            phase_label,
            e,
            model,
            api_url,
            llm_url,
            prompt_length,
            prompt_hash,
        )
        log_governance_event(
            "llm_request_exception",
            task_id=task_id,
            phase=phase_label,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            merge_round=merge_round,
            prompt_kind=prompt_kind,
            prompt_length=prompt_length,
            prompt_hash=prompt_hash,
            item_count=item_count,
            extra={"error": str(e)},
        )
        return {
            "ok": False,
            "message": f"词根治理失败: {str(e)}",
            "stage": phase_label,
            "prompt_kind": prompt_kind,
            "prompt_length": prompt_length,
            "llm_url": llm_url,
        }
    except ValueError as e:
        logger.error(
            "%s结果解析失败: %s | model=%s | api_url=%s | llm_url=%s | prompt_hash=%s",
            phase_label,
            e,
            model,
            api_url,
            llm_url,
            prompt_hash,
        )
        log_governance_event(
            "llm_parse_error",
            task_id=task_id,
            phase=phase_label,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            merge_round=merge_round,
            prompt_kind=prompt_kind,
            prompt_hash=prompt_hash,
            item_count=item_count,
            extra={"error": str(e)},
        )
        return {
            "ok": False,
            "message": "词根治理失败: 模型返回内容无法解析",
            "stage": phase_label,
            "prompt_kind": prompt_kind,
            "prompt_length": prompt_length,
            "llm_url": llm_url,
        }
    except Exception as e:
        logger.exception(
            "%s未知异常 | model=%s | api_url=%s | llm_url=%s | prompt_chars=%s | prompt_hash=%s",
            phase_label,
            model,
            api_url,
            llm_url,
            prompt_length,
            prompt_hash,
        )
        log_governance_event(
            "llm_unknown_exception",
            task_id=task_id,
            phase=phase_label,
            chunk_index=chunk_index,
            total_chunks=total_chunks,
            merge_round=merge_round,
            prompt_kind=prompt_kind,
            prompt_length=prompt_length,
            prompt_hash=prompt_hash,
            item_count=item_count,
            extra={"error": str(e)},
        )
        return {
            "ok": False,
            "message": f"词根治理失败: {str(e)}",
            "stage": phase_label,
            "prompt_kind": prompt_kind,
            "prompt_length": prompt_length,
            "llm_url": llm_url,
        }


def run_governance_llm_round(**kwargs) -> dict:
    return GovernanceLlmService(
        _run_governance_llm_round_once,
        log_governance_event,
        logger,
    ).run_round(**kwargs)


def run_governance_chunk(index: int, total_chunks: int, req: GovernanceRequest, prompt: str) -> Tuple[int, dict]:
    return GovernanceLlmService(
        _run_governance_llm_round_once,
        log_governance_event,
        logger,
    ).run_chunk(index, total_chunks, req, prompt)

def extract_create_table_content(response_content: str) -> str:
    if not response_content:
        return ""
    match = re.search(r'CREATE\s+TABLE', response_content, re.IGNORECASE)
    if not match:
        return response_content.strip()
    sql = response_content[match.start():].strip()
    fence = sql.find('```')
    if fence > 0:
        sql = sql[:fence].strip()
    return sql

def clean_ddl_response(response_content: str, table_name: str = "") -> Tuple[bool, str]:
    """清理LLM响应，提取有效的DDL内容
    
    Args:
        response_content: LLM的原始响应内容
        table_name: 表名（用于日志）
    
    Returns:
        Tuple[bool, str]: (是否有效, 清理后的DDL内容)
    """
    if not response_content:
        logger.warning(f"表 {table_name} 的LLM响应为空")
        return False, f"-- 生成失败: LLM响应为空"
    
    create_table_pattern = r'\bCREATE\s+TABLE\b'
    
    if not re.search(create_table_pattern, response_content, re.IGNORECASE):
        logger.warning(f"表 {table_name} 的LLM响应中未找到CREATE TABLE语句")
        
        lines = response_content.split('\n')
        clean_lines = []
        
        descriptive_patterns = [
            r'^已就绪',
            r'^根据',
            r'^我将',
            r'^以下是',
            r'^提示：',
            r'^说明：',
            r'^注意：',
            r'^【.*】.*请',
            r'^已收到',
            r'^好的',
            r'^明白',
            r'^收到后将',
            r'^请检查'
        ]
        
        for line in lines:
            stripped = line.strip()
            
            should_skip = False
            for pattern in descriptive_patterns:
                if re.match(pattern, stripped):
                    should_skip = True
                    break
            
            if not should_skip and stripped and not stripped.startswith('--'):
                clean_lines.append(line)
        
        filtered_content = '\n'.join(clean_lines).strip()
        
        if filtered_content:
            logger.info(f"表 {table_name} 使用过滤后的响应内容，长度: {len(filtered_content)}")
            return True, filtered_content
        
        warning_patterns = [
            r'请提供',
            r'需要',
            r'请补充',
            r'缺少',
            r'请输入'
        ]
        
        for pattern in warning_patterns:
            if pattern in response_content:
                return False, f"-- LLM需要更多信息：{response_content.strip()}"
        
        return False, f"-- 生成失败: LLM未生成有效的DDL语句（原始响应: {response_content[:100]}...)"
    
    lines = response_content.split('\n')
    clean_lines = []
    in_create_table = False
    
    descriptive_patterns = [
        r'^已就绪',
        r'^请提供',
        r'^根据',
        r'^收到后',
        r'^我将',
        r'^以下是',
        r'^提示：',
        r'^说明：',
        r'^注意：',
        r'^【.*】.*请',
        r'^已收到',
        r'^好的',
        r'^明白',
        r'^收到后将',
        r'^请检查'
    ]
    
    def should_skip_line(line: str) -> bool:
        """判断是否应该跳过该行"""
        stripped = line.strip()
        
        for pattern in descriptive_patterns:
            if re.match(pattern, stripped):
                return True
        
        if stripped.startswith('--'):
            return True
        
        return False
    
    for line in lines:
        stripped = line.strip()
        
        if re.search(create_table_pattern, stripped, re.IGNORECASE):
            in_create_table = True
        
        if in_create_table:
            if should_skip_line(line):
                continue
            else:
                clean_lines.append(line)
        else:
            if should_skip_line(line):
                continue
            else:
                if stripped and not stripped.startswith('#'):
                    clean_lines.append(line)
    
    clean_content = '\n'.join(clean_lines).strip()
    
    if not clean_content:
        return False, f"-- 生成失败: DDL内容为空"
    
    if not re.search(create_table_pattern, clean_content, re.IGNORECASE):
        return False, f"-- 生成失败: 未找到有效的CREATE TABLE语句"
    
    return True, remove_primary_key_clauses(clean_content)


async def governance_run(req: GovernanceRequest):
    runner = GovernanceRunner(
        normalize_industry_context=normalize_industry_context,
        input_service_factory=lambda: GovernanceInputService(
            load_effective_historical_roots,
            load_standard_roots,
            prepare_historical_roots_for_governance,
            filter_historical_roots_against_standard,
        ),
        load_standard=load_standard_roots,
        chunk_roots=chunk_roots_for_governance,
        build_prompt=build_governance_prompt,
        build_merge_prompt=build_governance_merge_prompt,
        run_chunk=run_governance_chunk,
        run_round=run_governance_llm_round,
        dedupe=dedupe_governed_roots,
        set_progress=set_governance_progress,
        log_event=log_governance_event,
        error_response=governance_error_response,
        logger=logger,
        chunk_size=GOVERNANCE_CHUNK_SIZE,
        merge_chunk_size=GOVERNANCE_MERGE_CHUNK_SIZE,
    )
    return await runner.run(req)

def parse_batch_table_excel(file_content: bytes) -> dict:
    logger.info("解析批量建表Excel文件")
    wb = openpyxl.load_workbook(io.BytesIO(file_content))
    tables = {}
    subject_domain_values = {}
    
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        headers = None
        row_num = 0
        
        for row in ws.iter_rows(values_only=True):
            row_num += 1
            
            if row_num == 1:
                headers = [str(cell).strip() if cell else '' for cell in row]
                continue
            
            if not row or all(not cell for cell in row):
                continue
            
            row_data = {headers[i]: str(row[i]).strip() if row[i] else '' for i in range(len(headers))}
            
            table_name = row_data.get('表名', '')
            table_layer = row_data.get('表分层', '').lower()
            subject_domain = row_data.get('主题域', '').strip().lower()
            field_name = row_data.get('字段名', '')
            field_type = get_excel_field_type(row_data) or resolve_field_type(field_name)
            
            if not table_name or not field_name:
                continue
            
            if table_name not in tables:
                tables[table_name] = {
                    'layer': table_layer,
                    'fields': [],
                    'user_specified_subject_domain': ''
                }
                subject_domain_values[table_name] = set()
            
            if subject_domain:
                subject_domain_values.setdefault(table_name, set()).add(subject_domain)
            
            tables[table_name]['fields'].append({
                'name': field_name,
                'type': field_type
            })
    
    for table_name, domains in subject_domain_values.items():
        if len(domains) > 1:
            conflict_values = ", ".join(sorted(domains))
            raise ValueError(f"表[{table_name}]存在多个冲突的主题域值: {conflict_values}，请统一后重试")
        if len(domains) == 1:
            tables[table_name]['user_specified_subject_domain'] = next(iter(domains))
    
    logger.info(f"Excel解析完成，共 {len(tables)} 张表")
    return tables


def generate_table_semantic_description(table_name: str, table_info: dict) -> str:
    """为批量建表生成包含语义信息的描述"""
    layer = table_info.get('layer', '')
    fields = table_info.get('fields', [])
    user_subject_domain = table_info.get('user_specified_subject_domain', '')
    
    field_names = [f['name'] for f in fields]
    field_types = [f['type'] for f in fields]
    
    semantic_parts = [f"表名：{table_name}"]
    semantic_parts.append(f"数据分层：{layer}")
    if user_subject_domain:
        semantic_parts.append(f"主题域缩写：{user_subject_domain}")
    semantic_parts.append(f"表用途：根据表名「{table_name}」及相关字段推断业务用途")
    
    if field_names:
        semantic_parts.append(f"字段列表（共{len(field_names)}个）：")
        for i, (name, ftype) in enumerate(zip(field_names, field_types), 1):
            semantic_parts.append(f"  {i}. {name}（{ftype}）")
    
    field_keywords = "、".join(field_names[:10])
    if len(field_names) > 10:
        field_keywords += f"等共{len(field_names)}个字段"
    semantic_parts.append(f"核心字段：{field_keywords}")
    
    return "\n".join(semantic_parts)


def normalize_single_table_schema(parsed_schema: dict) -> dict:
    table_name = str(parsed_schema.get("table_name", "") or "").strip()
    if not table_name:
        raise ValueError("未提取出表名")

    fields = parsed_schema.get("fields")
    if not isinstance(fields, list) or not fields:
        raise ValueError("未提取出有效字段")

    normalized_fields = []
    for field in fields:
        if not isinstance(field, dict):
            continue
        field_name = str(field.get("name", "") or "").strip()
        if not field_name:
            continue
        normalized_fields.append({
            "name": field_name,
            "type": str(field.get("type", "") or "").strip()
        })

    if not normalized_fields:
        raise ValueError("未提取出有效字段")

    return {
        table_name: {
            "layer": str(parsed_schema.get("layer", "") or "").strip().lower(),
            "fields": normalized_fields,
            "user_specified_subject_domain": str(
                parsed_schema.get("user_specified_subject_domain", "") or ""
            ).strip().lower()
        }
    }


def parse_single_text_to_table_schema(description: str, llm_config, db_type: str) -> dict:
    prompt_segment = render_prompt_segment(BASE_DIR, "text_schema_extract", {
        "db_type": db_type,
        "description": description,
    })

    result = LlmClient(requests_session, logger).chat(
        api_url=llm_config.api_url,
        api_key=llm_config.api_key,
        model=llm_config.model,
        messages=[
            {"role": "system", "content": prompt_segment["system_prompt"]},
            {"role": "user", "content": prompt_segment["user_prompt"]}
        ],
        max_tokens=2048,
        temperature=0,
        timeout=300,
        context_label="输入解析",
    )
    if not result.ok:
        raise ValueError(f"输入解析请求失败: {result.error_text}")

    parsed_schema = extract_json_object_from_text(result.content)
    if not parsed_schema:
        raise ValueError("输入解析未返回合法 JSON")
    if "tables" in parsed_schema:
        tables = parsed_schema.get("tables")
        if isinstance(tables, list) and len(tables) != 1:
            raise ValueError("输入解析返回了多张表")
        if isinstance(tables, list) and len(tables) == 1 and isinstance(tables[0], dict):
            parsed_schema = tables[0]
    return normalize_single_table_schema(parsed_schema)


def build_single_table_prompt_builder() -> SingleTablePromptBuilder:
    return SingleTablePromptBuilder(
        load_standards=load_standards,
        normalize_industry_context=normalize_industry_context,
        merge_standards_with_industry=merge_standards_with_industry,
        build_industry_context_block=build_industry_context_block,
        format_word_roots_for_prompt=format_word_roots_for_prompt,
        append_root_mode_constraints=append_root_mode_constraints,
        append_new_roots_instruction=append_new_roots_instruction,
        logger=logger,
    )


def generate_single_table_ddl(
    table_name: str,
    table_info: dict,
    word_roots: list,
    db_type: str,
    root_priority: str,
    custom_prompt: str = "",
    semantic_description: str = "",
    industry_context: str = "",
    abbr_max_len: int = DEFAULT_ABBR_MAX_LEN,
    identifier_case: str = "upper",
) -> str:
    return build_single_table_prompt_builder().build(
        table_name=table_name,
        table_info=table_info,
        word_roots=word_roots,
        db_type=db_type,
        root_priority=root_priority,
        custom_prompt=custom_prompt,
        semantic_description=semantic_description,
        industry_context=industry_context,
        abbr_max_len=abbr_max_len,
        identifier_case=identifier_case,
    )

def process_single_table_for_batch(
    table_name: str,
    table_info: dict,
    all_roots: list,
    db_type_name: str,
    root_match_priority: str,
    api_key: str,
    api_url: str,
    model: str,
    custom_prompt: str = "",
    semantic_description: str = "",
    industry_context: str = "",
    temperature: float = 0.3,
    abbr_max_len: int = DEFAULT_ABBR_MAX_LEN,
    identifier_case: str = "upper",
) -> Tuple[str, str, list]:
    return SingleTableGenerationService(
        prompt_builder=build_single_table_prompt_builder(),
        llm_client=LlmClient(requests_session, logger),
        get_system_prompt=get_system_prompt,
        clean_ddl_response=clean_ddl_response,
        extract_new_roots=extract_new_roots_from_response,
        remove_new_roots_markers=remove_new_roots_markers,
        logger=logger,
    ).process_for_batch(
        table_name=table_name,
        table_info=table_info,
        all_roots=all_roots,
        db_type_name=db_type_name,
        root_match_priority=root_match_priority,
        api_key=api_key,
        api_url=api_url,
        model=model,
        custom_prompt=custom_prompt,
        semantic_description=semantic_description,
        industry_context=industry_context,
        temperature=temperature,
        abbr_max_len=abbr_max_len,
        identifier_case=identifier_case,
    )


def build_structured_ddl_workflow() -> StructuredDdlWorkflow:
    from app.processors.field_processor import FieldProcessor
    from app.validators.unified_validator import UnifiedValidator

    def build_validation_service():
        return UnifiedValidationService(UnifiedValidationDependencies(
            ensure_not_cancelled=ensure_task_not_cancelled,
            update_progress=update_progress,
            load_word_roots=load_word_roots,
            load_standards=load_standards,
            render_prompt_segment=render_prompt_segment,
            get_system_prompt=get_system_prompt,
            build_identifier_case_prompt=build_identifier_case_prompt,
            build_llm_url=build_llm_url,
            add_deepseek_thinking_body=add_deepseek_thinking_body,
            extract_llm_content=extract_llm_content,
            post=requests_session.post,
            apply_identifier_case=apply_ddl_identifier_case,
            validator_factory=UnifiedValidator,
            prompt_segments_base_dir=BASE_DIR,
            logger=logger,
        ))

    def build_result_service():
        return GenerationResultService(GenerationResultDependencies(
            clear_cache=task_runtime.clear_batch_cache,
            save_history=save_ddl_history,
            set_result=task_runtime.set_result,
            update_progress=update_progress,
            cleanup_runtime=cleanup_task_runtime,
            logger=logger,
        ))

    return StructuredDdlWorkflow(
        ensure_not_cancelled=ensure_task_not_cancelled,
        resolve_workers=resolve_task_workers,
        resolve_abbr_max_len=resolve_abbr_max_len,
        normalize_identifier_case=normalize_identifier_case_mode,
        load_standards=load_standards,
        normalize_industry_context=normalize_industry_context,
        merge_standards=merge_standards_with_industry,
        filter_roots=filter_and_prepare_roots,
        field_processor_factory=lambda **kwargs: FieldProcessor(prompt_segments_base_dir=BASE_DIR, **kwargs),
        load_word_roots=load_word_roots,
        update_progress=update_progress,
        is_cancelled=is_task_cancelled,
        cancelled_error=BatchTaskCancelledError,
        mark_cancelled=mark_task_cancelled,
        mark_failed=mark_task_failed,
        set_cache=task_runtime.set_batch_cache,
        validation_service_factory=build_validation_service,
        result_service_factory=build_result_service,
        logger=logger,
    )


def run_structured_ddl_task(*args, **kwargs):
    return build_structured_ddl_workflow().run(*args, **kwargs)

def build_generation_input_service() -> GenerationInputService:
    """Bind current application collaborators so test doubles remain supported."""
    return GenerationInputService(GenerationInputDependencies(
        ensure_not_cancelled=ensure_task_not_cancelled,
        parse_batch_excel=parse_batch_table_excel,
        parse_text_schema=parse_single_text_to_table_schema,
        mark_cancelled=mark_task_cancelled,
        mark_failed=mark_task_failed,
        update_progress=update_progress,
        run_structured_task=run_structured_ddl_task,
        cancelled_error=BatchTaskCancelledError,
        logger=logger,
    ))


def process_batch_task(*args, **kwargs):
    return build_generation_input_service().process_batch(*args, **kwargs)


def process_text_generate_task(req: TextGenerateTaskRequest):
    return build_generation_input_service().process_text(req)


generation_task_service = GenerationTaskService(
    runtime=task_runtime,
    submit_background_task=submit_background_task,
    process_batch_task=process_batch_task,
    process_text_task=process_text_generate_task,
    logger=logger,
)
app.include_router(
    build_generation_task_router(
        generation_task_service,
        max_task_workers=MAX_TASK_WORKERS,
        mark_cancelled=mark_task_cancelled,
    )
)
app.include_router(build_task_progress_router(task_runtime))

prompt_segment_service = PromptSegmentService(BASE_DIR, logger)
app.include_router(build_prompt_segments_router(prompt_segment_service))

custom_prompt_service = CustomPromptService(
    CustomPromptRepository(
        prompt_path=Path(CUSTOM_PROMPT_FILE),
        builtin_prompt_path=Path(BUILTIN_PROMPT_FILE),
    ),
    logger,
)
db_connection_service = DbConnectionService(
    DbConnectionRepository(DB_CONNECTIONS_FILE, db_connections_lock, logger),
    encrypt_db_password,
    decrypt_db_password,
    test_native_connection,
    logger,
)
app.include_router(build_db_connections_router(db_connection_service))
ddl_history_service = DdlHistoryService(
    DdlHistoryRepository(HISTORY_FILE, history_lock, logger),
    db_connection_service.get,
    execute_native_ddl,
    logger,
)
app.include_router(build_ddl_history_router(ddl_history_service))
app.include_router(build_custom_prompt_router(custom_prompt_service))
standards_service = StandardsService(
    get_standards_repository(),
    DEFAULT_STANDARDS_CONTENT,
    refresh_system_prompt_cache,
    logger,
)
app.include_router(build_standards_router(
    standards_service,
    parse_docx_content,
    parse_excel_to_text,
    parse_csv_content,
))
def merge_new_roots_with_lock(roots):
    with roots_lock:
        merge_and_save_roots(roots)


root_catalog_service = RootCatalogService(
    load_standard_roots,
    save_standard_roots,
    load_effective_historical_roots,
    save_effective_historical_roots,
    normalize_standard_root_record,
    enrich_standard_roots_with_historical_types,
    BUSINESS_DOMAINS,
    load_word_roots,
    merge_new_roots=merge_new_roots_with_lock,
)
app.include_router(build_root_catalog_router(root_catalog_service))
governance_service = GovernanceService(
    load_effective_historical_roots,
    get_governance_progress,
    governance_run,
    apply_governance_result,
    normalize_governed_root,
    save_effective_historical_roots,
    add_to_historical_roots,
)
app.include_router(build_governance_router(governance_service))
llm_connection_service = LlmConnectionService(
    post=lambda *args, **kwargs: requests_session.post(*args, **kwargs),
    build_url=build_llm_url,
    add_thinking_body=add_deepseek_thinking_body,
    logger=logger,
)
app.include_router(build_llm_connection_router(llm_connection_service))
file_parse_service = FileParseService(
    parse_excel_content,
    parse_excel_to_text,
    parse_docx_content,
    parse_csv_roots,
    parse_csv_content,
    parse_word_roots_text,
    logger,
)
app.include_router(build_file_parse_router(file_parse_service))
app.include_router(build_workspace_templates_router(WorkspaceTemplateService(logger)))
app.include_router(build_logs_router(LogService(LogRepository(LOG_DIR), lambda: os.path.basename(LOG_FILE), logger)))


if getattr(sys, 'frozen', False):
    exe_dir = os.path.dirname(sys.executable)
    meipass_dir = getattr(sys, '_MEIPASS', exe_dir)
    frontend_candidates = [
        os.path.join(meipass_dir, 'frontend'),
        os.path.join(meipass_dir, 'frontend', 'dist'),
        os.path.join(exe_dir, 'frontend'),
        os.path.join(exe_dir, 'frontend', 'dist'),
    ]
else:
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    frontend_candidates = [
        os.path.join(project_root, 'frontend', 'dist'),
        os.path.join(project_root, 'frontend'),
    ]

frontend_dir = next((path for path in frontend_candidates if os.path.exists(path)), None)
if frontend_dir:
    logger.info(f'前端文件已加载，目录: {frontend_dir}')
    app.mount('/', StaticFiles(directory=frontend_dir, html=True), name='frontend')
else:
    logger.warning('=' * 60)
    logger.warning('WARNING: 前端文件未找到！')
    for candidate in frontend_candidates:
        logger.warning(f'  已检查路径: {candidate}')
    logger.warning('  开发环境请先构建前端，打包环境请确保 frontend 或 frontend/dist 随程序分发')
    logger.warning('=' * 60)








