# AutoDW-New 项目索引

> 索引基线：2026-09-11。本文件用于快速定位项目，不替代源代码。项目结构或行为发生变化时，只更新受影响的章节。

## 1. 项目结构

```text
AutoDW-New/
  backend/
    app/
      api/             FastAPI 路由
      application/     应用服务与业务流程
      config/          运行时示例与配置辅助模块
      domain/          命名与字段类型规则
      infrastructure/  数据库适配器
      processors/      字段级命名与 DDL 准备
      repositories/    JSON/文件持久化
      schemas/         请求与响应契约
      validators/      DDL 与模型校验
    builtin/           内置提示词与规范兜底文件
    standards/         已保存的规范文件
    test_*.py          后端回归测试与单元测试
    start.py           后端启动入口
  frontend/
    src/
      api/             HTTP 请求封装
      composables/     共享工作流状态与操作
      modules/         功能模块与展示组件
      styles/          应用样式
      App.vue          顶层组合与部分遗留流程持有者
    tests/             Vitest 组件/组合式函数测试
  scripts/             本地验证脚本
  ARCHITECTURE.md      架构说明与边界
  MIGRATION_STATUS.md  重构状态与验证记录
```

以下内容不纳入索引：`backend/build`、`backend/dist`、`backend/logs`、Python 缓存、`frontend/node_modules`、`frontend/dist`、密钥，以及不属于接口或稳定配置的运行时数据。

## 2. 后端模块索引

| 区域 | 关键文件 | 职责 |
| --- | --- | --- |
| 组合根 | `backend/app/main.py` | 创建 FastAPI 应用、组装服务、保留兼容辅助逻辑并注册路由。 |
| HTTP API | `backend/app/api/` | 提供生成、历史、配置、文件、治理、词根、规范和模板等路由。 |
| 任务生命周期 | `application/generation_task_service.py`、`application/task_runtime.py` | 启动后台任务，提供进度、结果、取消和批量缓存。 |
| 输入处理 | `application/generation_input_service.py` | 在结构化生成前解析批量 Excel 或文本输入。 |
| DDL 流程 | `application/structured_ddl_workflow.py` | 协调字段生成、校验、结果持久化和历史记录。 |
| 字段生成 | `application/field_generation_service.py`、`processors/field_processor.py` | 规范化字段、匹配/拆分词根，仅为未解析词根调用 LLM，并组装 DDL。 |
| 命名与类型 | `domain/naming/`、`domain/types/`、`name_normalizer.py`、`sql_case.py` | 管理标识符、词根选择、字段类型解析和大小写策略。 |
| 校验 | `application/unified_validation_service.py`、`validators/` | 校验 DDL、修正字段问题并报告违规项。 |
| 持久化 | `repositories/` | 通过受控服务读写本地 JSON 和密钥材料。 |
| 数据库执行 | `infrastructure/database/native_ddl_executor.py`、`application/ddl_history_service.py` | 仅通过配置的连接执行选定的 DDL 历史记录。 |

新增或修改路由时，必须同步更新本表和对应的 schema/service 条目。

## 3. API 索引

| 路由分组 | 代表性路由 | 负责模块 |
| --- | --- | --- |
| DDL 生成 | `/api/generate-ddl`、`/api/batch-generate-ddl`、`/api/text-generate-ddl-task`、`/api/batch-result/{task_id}`、`/api/progress/{task_id}` | `api/generation_tasks.py` 及组合根中的兼容路由 |
| 批量控制 | `/api/batch-task/{task_id}/cancel`、`/api/batch-cache/{task_id}` | `api/generation_tasks.py` |
| 历史记录 | `/api/ddl-history`、`/api/ddl-history/{record_id}/execute` | `api/ddl_history.py` |
| 文件与模板 | `/api/parse-file`、`/api/download-template`、`/api/download-batch-template` | `api/file_parse.py`、`api/workspace_templates.py` |
| 配置 | `/api/db-connections`、`/api/test-connection`、`/api/custom-prompt`、`/api/standards` | `backend/app/api/` 下对应功能路由 |
| 治理与词根 | `/api/governance/*`、`/api/word-roots`、`/api/history-fields` | `api/governance.py`、`api/root_catalog.py` |

## 4. 前端索引

| 区域 | 关键文件 | 职责 |
| --- | --- | --- |
| 应用外壳 | `modules/shell/ApplicationShell.vue` | 导航和页面标题展示。 |
| 单表生成 | `modules/generation/SingleTableGenerationWorkbench.vue` | 单表表单和 DDL 结果展示；生成动作仍由父级保留。 |
| 批量生成 | `modules/generation/BatchGeneration*.vue` | 批量输入、预览、进度和结果展示。 |
| 历史记录 | `modules/history/` | 历史列表、SQL 详情和执行对话框展示。 |
| 配置 | `modules/config/` | LLM 项目配置和数据库连接面板。 |
| 治理 | `modules/governance/` | 词根治理和词根目录展示。 |
| HTTP 封装 | `src/api/` | 每个后端功能对应一个前端请求封装。 |
| 共享工作流 | `src/composables/` | 任务轮询、配置、词根目录和工作区操作。 |
| 顶层组合 | `App.vue`、`useWorkspaceApp.js` | 菜单、对话框状态、API 操作及剩余遗留流程协调。 |

## 5. 稳定数据与配置文件

| 路径 | 用途 | 处理要求 |
| --- | --- | --- |
| `backend/word_roots.json` | 用户/遗留词根 | 保持 UTF-8 和现有词根语义。 |
| `backend/standard_roots.json` | 受治理的标准词根 | 用于命名治理。 |
| `backend/historical_roots.json` | 历史词根候选 | 用于治理流程。 |
| `backend/dev_standards.json`、`backend/standards/` | 当前及已保存的开发规范 | 规范变更后必须刷新提示词上下文。 |
| `backend/custom_prompt.txt` | 自定义提示词 | 保持提示词兼容性。 |
| `backend/builtin/` | 内置提示词和规范兜底 | 默认行为改变时同步更新。 |
| `backend/ddl_history.json` | 生成的 DDL 历史及执行元数据 | 只有历史记录才能进入数据库执行流程。 |
| `backend/db_connections.json` | 已保存的连接元数据 | 不记录密码或解密后的凭据。 |
| `backend/db_secret.key` | 本地密钥材料 | 不提交，也不在索引中记录具体内容。 |

## 6. 主要数据流程

### 单表生成

```text
Vue 表单 -> /api/generate-ddl -> 提示词/上下文组装 -> LLM -> DDL 清理/校验 -> 返回结果
```

该流程只生成和返回 DDL，不执行 SQL。

### 批量生成

```text
Excel 上传或文本输入 -> 输入解析 -> 标准化表结构
  -> 字段分组/词根匹配 -> 未解析词根由 LLM 翻译
  -> 本地字段映射 -> DDL 组装 -> 校验/修正
  -> 结果/缓存/历史记录
```

批量生成采用字段级处理，并使用受限的任务并发。

### 历史 DDL 执行

```text
历史记录 -> 选择数据库连接 -> 原生 DDL 执行器 -> 执行结果写回历史记录
```

任何生成接口都不得直接执行数据库写入。

## 7. 指标建模目标链路

当前仍是规划能力，尚未实现：

```text
指标文档 Excel
  -> 指标标准化与来源引用校验
  -> 星型/雪花模型候选方案
  -> 用户确认或修改
  -> DIM/DWD 建表清单中间结构
  -> 现有字段命名与 DDL 流程
```

首期约束：

- Excel 是正式输入契约。
- 每个指标应提供名称、定义、计算方式、统计粒度/时间粒度，以及来源 SQL 或来源表名。
- 来源 SQL 只作为元数据和建模依据，不执行。
- 系统推荐星型或雪花模型，用户确认后才能继续。
- 确认后的模型转换为现有 `tables -> {layer, fields, subject domain}` 结构。
- 首期生成 DIM/DWD 表定义和 DDL；ODS 到 DIM/DWD 的装载 SQL 留待后续实现。

## 8. 测试与交付索引

后端测试位于 `backend/test_*.py`，覆盖字段级批量生成、命名/词根治理、校验、数据库语法、进度、历史并发和路由行为。前端测试位于 `frontend/tests/`，覆盖已抽取的模块和组合式函数。

主要命令：

```powershell
cd backend
python -m pytest -q

cd ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build

cd ..
.\scripts\verify.ps1
```

打包使用 `backend/` 下的 PyInstaller spec 文件；生成的打包输出不纳入项目索引。

## 9. 当前迁移状态与已知限制

- 重构已隔离在 `AutoDW-New`，原工程保持不变。
- 大部分后端功能切片和主要前端视图已经模块化。
- 词根目录工作流仍有部分协调逻辑位于 `App.vue`。
- 前端可选的 `xlsx` vendor chunk 仍是性能优化项。
- 需要单独启动 API/LLM 的外部服务测试仍被跳过。
- 一次性打包运行时 HTTP 冒烟测试仍是交付优化项。

权威迁移细节和历史验证数据见 `MIGRATION_STATUS.md`。

## 10. 索引更新清单

每次改动只更新受影响的章节：

- 新增/删除目录或模块：更新项目结构和对应模块表。
- 新增/修改 API 或 schema：更新 API 索引和后端负责模块。
- 改变工作流或边界：更新主要数据流程及 `AGENTS.md` 核心不变量。
- 新增数据/配置文件：更新稳定数据表；密钥和运行时输出除外。
- 新增测试或命令：更新测试与交付索引。
- 完成迁移事项：更新 `MIGRATION_STATUS.md`。
- 指标建模发生变化：更新指标建模目标链路及当前状态。
