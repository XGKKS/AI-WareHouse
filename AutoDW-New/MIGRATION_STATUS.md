# 重构迁移状态

## 已完成

- 重构已隔离在 `AutoDW-New`，原工程未被本项目修改。
- 根目录已建立 `AGENTS.md` 和 `PROJECT_INDEX.md`，用于记录代理规则、模块/API 索引、稳定边界、验证命令和定向维护策略。
- 后端功能切片已按 API、应用服务和仓储层组织，覆盖提示词、提示词分段、DDL 历史、数据库连接、规范、词根目录、日志、模板、文件解析和 LLM 连接测试。
- 生成任务的输入、运行时、字段生成、结果持久化和统一校验已拆分为应用服务。单表生成仍为只生成 DDL；数据库执行仍只允许从 DDL 历史记录发起。
- 前端请求已统一放在 `src/api` 下；应用外壳、历史记录、提示词分段、数据库连接、单表生成、批量生成和词根治理工作台已完成主要模块抽取。
- 打包内容包含前端资源、内置提示词、开发规范、历史词根、标准词根和用户词根。

## 待完成工作

| 区域 | 当前边界 | 完成依据 |
| --- | --- | --- |
| 项目文档 | 持续同步 `AGENTS.md` 和 `PROJECT_INDEX.md`，覆盖结构、API、流程、持久化和测试入口变化。 | 每次项目改动只检查并更新受影响的索引章节。 |
| 前端 | 可见功能页、DDL 历史对话框、配置对话框和词根目录对话框已模块化。数据库连接和 LLM 配置工作流已进入 `useDbConnections` 和 `useLlmConfig`；词根目录工作流仍有部分逻辑在 `App.vue`。 | 将剩余词根目录工作流迁移到功能组合式函数。 |
| 性能 | Element Plus 已采用直接组件 ESM 引入；批量生成和治理工作流保持独立异步 chunk。 | 可选的 `xlsx` vendor chunk 仍约为 `424 KB`，后续可继续延迟加载或优化。 |
| 测试规范 | CI 已执行后端测试、前端测试、lint、格式检查和生产构建；两个需要单独启动本地 API 和 LLM 的测试已明确跳过。 | 增加覆盖率阈值，并用受控集成夹具替代外部服务测试。 |
| 交付 | 前端构建和 PyInstaller 打包由本地验证脚本及手动触发的 CI 打包任务完成。 | 在 CI 中增加一次性打包运行时 HTTP 冒烟测试。 |
| 指标建模 | 指标文档 Excel -> 维度建模 -> 用户确认 -> DIM/DWD 建表清单的目标链路尚未实现。 | 完成指标文档输入、模型中间结构、星型/雪花推荐、用户确认和现有 DDL 流程接入。 |

## 当前验证状态

后端工作目录为 `backend`：

```powershell
python -m pytest -q
python -m PyInstaller --noconfirm AI-WarHouse.spec
```

当前后端测试记录为 `136 passed, 2 skipped`，没有返回值告警。最近一次打包内容包含 `standard_roots.json`、`historical_roots.json` 和 `word_roots.json`，位置为 `dist/AutoDW/_internal`。

前端工作目录为 `frontend`：

```powershell
npm.cmd test
npm.cmd run lint
npm.cmd run format:check
npm.cmd run build
```

当前前端测试记录为 `12` 个测试文件、`19` 个测试通过。应用入口脚本压缩后约为 `57 KB`；直接引入 Element Plus 组件后，JavaScript vendor chunk 从 `929 KB` 降至约 `452.5 KB`，生产构建没有 chunk 大小警告。

项目根目录的完整验证命令：

```powershell
.\scripts\verify.ps1
```

CI 配置位于 `.github/workflows/verify.yml`，同时支持手动触发 Windows 打包并发布可执行文件产物。

## 维护要求

- 代码、API、目录、配置、持久化结构、工作流或测试入口发生变化时，先根据 `AGENTS.md` 定位范围。
- 只更新受影响的 `PROJECT_INDEX.md` 章节，不因局部实现而全量重写索引。
- 稳定边界或核心不变量变化时，同步更新 `AGENTS.md`。
- 迁移项目完成、延期或边界变化时，同步更新本文件。
- 不将 `backend/build`、`backend/dist`、`backend/logs`、依赖目录、缓存、密钥和运行时数据纳入索引或迁移说明。
