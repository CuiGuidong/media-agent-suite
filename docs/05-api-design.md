# 05 API 设计

API 面向业务，不暴露 browser-bridge 内部细节。所有对 browser-bridge 的调用由后端封装。前端不直接访问 browser-bridge。

## 健康检查

```http
GET /health
GET /health/browser-bridge
```

## 选题

```http
GET /api/topics
POST /api/topics
GET /api/topics/{topic_id}
PATCH /api/topics/{topic_id}
POST /api/topics/{topic_id}/approve
POST /api/topics/{topic_id}/archive
```

## 文案

```http
POST /api/topics/{topic_id}/drafts
GET /api/drafts/{draft_id}
PATCH /api/drafts/{draft_id}
POST /api/drafts/{draft_id}/variants
```

## 发布任务

```http
POST /api/publish-tasks
GET /api/publish-tasks
GET /api/publish-tasks/{task_id}
POST /api/publish-tasks/{task_id}/prepare
POST /api/publish-tasks/{task_id}/mark-published
POST /api/publish-tasks/{task_id}/cancel
```

## 指标

```http
GET /api/posts/{post_id}/metrics
POST /api/posts/{post_id}/collect-metrics
GET /api/metrics/overview
```

## 对标博主

```http
GET /api/creators
POST /api/creators
GET /api/creators/{creator_id}
POST /api/creators/{creator_id}/collect
GET /api/creators/{creator_id}/posts
```

## AI

```http
POST /api/ai/topics/generate
POST /api/ai/copywriting/generate
POST /api/ai/copywriting/rewrite-for-platform
POST /api/ai/review/post-performance
```
