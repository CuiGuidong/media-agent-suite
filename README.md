# media-agent-suite

AI 自媒体运营工作台：围绕选题、文案、多平台发布准备、作品监控、粉丝增长监控、对标博主追踪、热点发现和数据复盘形成闭环。

本项目是独立业务系统，不直接操作浏览器，不直接编写站点 DOM 规则，而是通过外部 `browser-bridge` 服务完成真实浏览器页面读取与操作。

## 外部依赖

- browser-bridge 本地路径：`/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project`
- browser-bridge GitHub：`https://github.com/CuiGuidong/browser-bridge`

## 固定技术栈

后端：Python 3.11+、FastAPI、SQLAlchemy 2.x、Alembic、Pydantic Settings、MySQL 8.x、APScheduler。

前端：React、Vite、TypeScript、Tailwind CSS、shadcn/ui 风格、Recharts。

AI：OpenAI-compatible LLM 接口（模型通过 `.env` 配置），可扩展接入 Dify、LM Studio。

浏览器执行：外部 `browser-bridge` HTTP API。

## 已实现功能

- 选题库（CRUD、状态机、批准/归档）
- 文案草稿 + 多平台版本管理
- 发布任务 + browser-bridge 准备发布 + 人工确认流程
- 已发布作品入库 + 指标时间序列快照 + APScheduler 定时采集
- 对标博主监控看板（URL 自动解析、主页快照、作品互动快照、去重、完整文案存储）
- 热点发现（7 平台热榜 + 关键词搜索、AI 分类评分、自动创建选题）
- AI 数据复盘（单作品趋势分析、异常识别、运营建议）
- Dashboard 首页（今日总览）、热点发现页、对标博主监控页

## 未实现功能

- AI 选题生成、文案生成/改写（`POST /api/ai/topics/generate`、`POST /api/ai/copywriting/*`）
- 前端子视图（选题池/文案/发布/数据复盘独立页面）
- 账号/平台管理 CRUD
- PublishedPost 自动创建

## 开发入口

1. `AGENTS.md` — Agent 最高优先级开发说明
2. `docs/index.md` — 文档导航地图
3. `docs/architecture.md` — 系统架构和状态机
4. `docs/domain-model.md` — 领域模型（16 张表）
5. `docs/interfaces.md` — API 端点
6. `.agents/invariants.yaml` — 不可违反的约束
7. `.agents/task-board.yaml` — 任务看板

## 本地配置

```bash
cp .env.example .env
# 编辑 .env 配置 MySQL、browser-bridge、LLM
# 详细步骤见 docs/operations.md
```

## 快速启动

```bash
./scripts/start.sh          # 启动全部（API + Worker + Dashboard）
./scripts/start.sh stop     # 停止全部
./scripts/start.sh status   # 查看状态
```
