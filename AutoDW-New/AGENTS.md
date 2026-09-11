# AutoDW-New 项目代理说明

## 项目边界

- 当前目录是独立的 `AutoDW-New` 重构分支。
- 除非用户明确要求，不得修改 `AutoDW-New` 之外的原工程文件。
- 每次处理项目任务时，先阅读本文件，再根据 `PROJECT_INDEX.md` 定位最小相关代码范围。
- 只有当任务涉及架构、迁移状态，或索引无法覆盖的边界问题时，才继续阅读 `ARCHITECTURE.md` 和 `MIGRATION_STATUS.md`。

## 沟通语言

- 后续默认使用中文回复、说明实现过程和汇报结果。
- 代码、路径、API、类名、函数名、命令和技术名词保留项目中的原文形式。
- 如果用户明确要求其他语言，再按用户要求切换。

## 项目定位

AutoDW-New 是一个本地运行、桌面优先的 FastAPI + Vue 3 + Element Plus 数仓建表 DDL 工作台，支持从建表需求、批量 Excel 输入生成并校验 DDL，并计划支持指标文档驱动的维度建模。

## 快速入口

- 后端组合根：`backend/app/main.py`
- 请求与响应模型：`backend/app/schemas/requests.py`
- 批量输入与任务生命周期：`backend/app/application/generation_input_service.py`、`backend/app/application/generation_task_service.py`
- 结构化 DDL 流程：`backend/app/application/structured_ddl_workflow.py`
- 字段命名与词根匹配：`backend/app/processors/field_processor.py`
- DDL 校验：`backend/app/application/unified_validation_service.py`、`backend/app/validators/ddl_validator.py`
- 前端外壳与工作流组合：`frontend/src/App.vue`、`frontend/src/composables/useWorkspaceApp.js`
- 前端功能模块：`frontend/src/modules/`
- 详细项目索引：`PROJECT_INDEX.md`

## 核心不变量

- 单表生成只返回 DDL 和校验结果，不直接写入数据库。
- 数据库执行只允许针对已经保存到历史记录中的 DDL。
- 批量生成保持字段级处理流程，不改为逐表整包调用 LLM。
- 表名和字段名必须继续遵循词根治理、标识符大小写和统一校验规则。
- 本地 JSON 持久化必须保持 UTF-8；已有原子写入机制不得被破坏。
- 不得把密码、API Key 或解密后的数据库凭据写入文档，也不得在列表接口中返回这些敏感信息。
- 应用保持单进程、本地文件存储；除非有明确需求，不引入微服务、队列、多租户或分布式基础设施。

## 当前目标能力

规划中的目标链路：

```text
指标文档 Excel -> 维度模型 -> 用户确认 -> DIM/DWD 建表清单 -> 现有 DDL 流程
```

首期只生成 DIM/DWD 表定义和 DDL。来源 SQL 或来源表只作为建模元数据和依据，不执行。模型策略采用系统推荐加用户确认，同时支持星型模型和雪花模型。

## 代码与索引维护规则

每次修改代码、API、目录、配置、持久化结构、业务流程或测试入口后，必须检查：

1. `PROJECT_INDEX.md` 是否需要定向更新。
2. 稳定不变量、边界、入口或验证命令发生变化时，是否需要更新本文件。
3. 迁移事项完成或边界变化时，是否需要更新 `MIGRATION_STATUS.md`。
4. 最终回复中说明是否维护了项目索引。

如果只是局部实现，且没有改变外部契约，只更新受影响的索引条目，不重建整份索引。构建产物、依赖目录、缓存、日志、密钥和运行时生成数据不纳入索引。

## 验证命令

优先执行与改动范围匹配的最小验证：

```powershell
# 后端，工作目录为 backend
python -m pytest test_progress_sync.py test_history_concurrency.py test_batch_field_level_pipeline.py -q

# 前端，工作目录为 frontend
npm.cmd test
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build

# 完整本地验证，工作目录为项目根目录
.\scripts\verify.ps1
```

Windows 环境下如果 PowerShell 的 `npm` 命令不可用，使用 `npm.cmd`。
