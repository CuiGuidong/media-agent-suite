# AGENTS.md

本文件是 AI Coding Agent 的最高优先级开发说明。任何 Agent 开发前必须先读本文件。

---

## 项目定位

`media-agent-suite` 是一个自媒体运营业务系统。

它不是浏览器自动化工具，不是站点适配工具，也不是 `browser-bridge` 的子模块。

## 外部依赖：browser-bridge

`browser-bridge` 是外部浏览器基础设施项目。

- 本地路径：`/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project`
- GitHub：`https://github.com/CuiGuidong/browser-bridge`

本项目只通过 HTTP API 调用 `browser-bridge`。

如需理解浏览器执行能力、站点 adapter、workflow 或 API，请去上述路径阅读 `browser-bridge` 的 README、docs 和代码，不要把其内部设计复制到本项目文档或代码中。

## 与 browser-bridge 会话协作

`media-agent-suite` 维护需求源：

```text
docs/contracts/browser-bridge-adaptation.md
```

`browser-bridge` 维护实现合同：

```text
/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project/docs/contracts/media-agent-suite-contract.md
```

两个会话可修改这两份合同文档，但不要修改对方项目代码。已完成并验收的需求要及时从活跃需求清理到已完成摘要，并在备注中记录时间、修改者、改动和原因。

### 协作工作流

跨会话或跨 Agent 沟通模仿 GitHub issue：每个需求必须是可独立理解、可验收、可关闭的条目。

1. 发现 browser-bridge 缺少某项能力时，不自行绕过，不直接操作浏览器，不在本项目写 DOM selector，不调用第三方平台 API。
2. 在 `docs/contracts/browser-bridge-adaptation.md` 的“当前活跃需求”新增 issue-like 条目，写清问题、期望合同、优先级、验收方式和边界。
3. 在文末“补充说明 / 跨会话备注”表格中追加记录，注明时间、修改者、改动和原因。
4. browser-bridge 侧读到需求后，会在其实现合同文档中同步条目、状态、交付接口和验证证据。
5. 如果该能力确实属于基座缺失，等待 browser-bridge 交付；本项目只能优雅报错、显示能力缺失或暂停相关业务流程。
6. 验收通过后，将需求从“当前活跃需求”移入“已完成能力摘要”，并确认 `BrowserBridgeClient` 仍是唯一访问层。

issue-like 条目格式：

```markdown
### MAS-BB-YYYYMMDD-序号：一句话标题

- 状态：proposed | accepted | in_progress | blocked | delivered | verified | closed
- 优先级：high | medium | low
- 业务场景：哪个业务流程被阻塞
- 问题描述：现象、错误、缺失字段或具体数据样例
- 期望合同：site/workflow/kind、params、返回字段、错误码或能力发现要求
- 边界说明：哪些业务逻辑不应进入 browser-bridge
- 验收方式：media-agent-suite 如何确认可用
```

## 不可违反的边界

1. 不得直接操作浏览器。
2. 不得在本项目中直接写站点 DOM 选择器。
3. 不得把 `browser-bridge` 代码复制进本项目。
4. 不得把数据库改成 SQLite 或 PostgreSQL。
5. 不得随意新增技术栈。
6. 所有浏览器页面能力必须通过 `packages/integrations/browser_bridge` 封装。
7. 所有指标必须保存时间序列快照，不得只保存最新值。
8. 高风险发布动作默认停在人确认前。
9. API、Worker、Dashboard 必须围绕业务领域模型开发，不能做成纯脚本集合。
10. 任务必须从 `.agents/task-board.yaml` 中领取，并更新完成状态。
11. 不得绕过 browser-bridge 直接调用任何第三方平台 API（包括公开 API、CDN、GraphQL 等）。所有平台数据获取必须通过 `BrowserBridgeClient` 调用 browser-bridge HTTP API 完成。
12. browser-bridge 能力缺失时，不得在本项目内做临时浏览器自动化、页面抓取或平台 API 替代实现；必须通过跨项目合同提需求。

## 固定技术栈

后端：Python 3.11+、FastAPI、SQLAlchemy 2.x、Alembic、Pydantic Settings、MySQL 8.x、APScheduler。

前端：React、Vite、TypeScript、Tailwind CSS、shadcn/ui 风格、Recharts。

AI：OpenAI-compatible 作为默认接口，Dify、LM Studio 作为可扩展 provider。

## 开发工作流

每次开发前：

1. 阅读当前任务。
2. 阅读相关 docs。
3. 检查 `.agents/invariants.yaml`。
4. 给出简短计划。
5. 修改最少必要文件。
6. 运行相关检查。
7. 更新任务状态或说明未完成原因。

## 文档路由

| 任务类型 | 必读文档 |
|---------|---------|
| 新功能 | `docs/architecture.md` → `docs/domain-model.md` → `docs/interfaces.md` → `.agents/invariants.yaml` |
| Bug / 异常 | `docs/operations.md` → `.agents/quality-gates.md` → 相关 service 文件 |
| browser-bridge 集成 | `docs/contracts/browser-bridge.md` → `docs/contracts/browser-bridge-adaptation.md` |
| AI / Agent 开发 | `packages/agents/review_agent.py`（参考模式）→ `docs/interfaces.md` AI 节 |
| 前端变更 | `apps/dashboard/src/lib/api.ts` → 对应页面文件 → `docs/interfaces.md` |
| 数据库迁移 | `docs/domain-model.md` → `packages/storage/models.py` → `migrations/` |
| 运维问题 | `docs/operations.md` |

## 流程边界

代码、配置或项目事实文档变更达到"可独立解释、可独立回滚"边界时，执行 `finalize-change`：对齐文档、运行验证、精确暂存、本地 commit。默认不 push。

设计规格、实施计划等过程产物不自动提交，除非用户明确要求。

## 验收命令

```bash
make compile && make lint && make test        # Python 后端
cd apps/dashboard && npm run build            # 前端（涉及 Dashboard 变更时）
```

## 当前优先任务

T001-T015 全部完成。下一步见 `.agents/task-board.yaml` backlog 和 `docs/capabilities.md`。
