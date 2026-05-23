# 接口

API 面向业务，不暴露 browser-bridge 内部细节。所有对 browser-bridge 的调用由后端封装。前端不直接访问 browser-bridge。

## API 服务

- 基础 URL：`http://localhost:18080`
- 交互式文档：`http://localhost:18080/docs`
- 环境变量：`APP_PORT`（默认 18080）

## 健康检查

```http
GET /health
GET /health/browser-bridge
```

## 选题

```http
GET    /api/topics
POST   /api/topics
GET    /api/topics/{topic_id}
PATCH  /api/topics/{topic_id}
PATCH  /api/topics/{topic_id}/status
POST   /api/topics/{topic_id}/approve
POST   /api/topics/{topic_id}/archive
```

## 文案

```http
POST   /api/topics/{topic_id}/drafts
GET    /api/drafts
GET    /api/drafts/{draft_id}
PATCH  /api/drafts/{draft_id}
POST   /api/drafts/{draft_id}/variants
GET    /api/variants
PATCH  /api/variants/{variant_id}/status
```

## 发布任务

```http
POST   /api/publish-tasks
GET    /api/publish-tasks
GET    /api/publish-tasks/{task_id}
POST   /api/publish-tasks/{task_id}/prepare
```

## 指标

```http
GET    /api/metrics/overview
GET    /api/metrics/posts/{post_id}
POST   /api/metrics/posts/{post_id}/collect
```

## 运营数据

```http
GET    /api/accounts
GET    /api/posts
```

## 对标博主

```http
POST   /api/creators/resolve-url        # 粘贴 URL 自动识别平台 + 解析主页
POST   /api/creators                     # 创建对标（自动拉取初始快照 + 近期作品）
GET    /api/creators
GET    /api/creators/{creator_id}
PATCH  /api/creators/{creator_id}        # 编辑备注/标签/状态
DELETE /api/creators/{creator_id}        # 级联删除
POST   /api/creators/{creator_id}/collect  # 手动采集（追加快照 + 去重新作品）
GET    /api/creators/{creator_id}/posts    # 分页作品列表 ?page=&size=
GET    /api/creators/{creator_id}/snapshots # 主页指标快照历史
```

## 热点发现

```http
GET    /api/trending                     # 热点列表 ?mode=&category=&platform=&page=&size=&sort=&order=
GET    /api/trending/categories          # 分类列表
PUT    /api/trending/categories/{id}     # 更新分类配置
GET    /api/trending/keywords            # 关键词列表
POST   /api/trending/keywords            # 新增关键词
DELETE /api/trending/keywords/{id}       # 删除关键词
GET    /api/trending/status              # 最近采集时间
POST   /api/trending/collect             # 手动触发采集
GET    /api/trending/{item_id}           # 热点详情
POST   /api/trending/{item_id}/to-topic  # 热点转选题
```

## AI 数据复盘（已实现）

```http
POST   /api/ai/review/post-performance  # 单作品 AI 趋势分析
```

`ReviewAgent` 封装 LLM 调用，`ReviewService` 负责业务编排。结果不持久化。

## AI 内容能力（未实现）

```http
POST   /api/ai/topics/generate
POST   /api/ai/copywriting/generate
POST   /api/ai/copywriting/rewrite-for-platform
```

路由已预留，Agent 类仅有骨架（`TopicAgent`、`CopywritingAgent`）。`ReviewAgent` 已实现，可作为参考模式。

## browser-bridge 调用方式

所有 browser-bridge 调用通过 `packages/integrations/browser_bridge/client.py` 封装。

调用入口：
- `health()` — 检查 browser-bridge 可用性
- `run_workflow(site, workflow, params, timeout_seconds)` — 执行工作流
- `read_site(site, kind, params, timeout_seconds)` — 读取页面数据
- `perform_action(site, kind, params, timeout_seconds)` — 执行页面操作

请求字段使用 `params`，不得使用旧的 `payload`。`/site/read` 和 `/site/action` 使用 `kind` 表示站点原子能力。

详细合同见 `contracts/browser-bridge.md`。
