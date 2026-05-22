# 系统能力

## 业务闭环

```text
对标博主 / 热点 / 手动灵感
  -> 选题库
    -> AI 辅助大纲和文案
      -> 多平台版本
        -> 发布任务
          -> browser-bridge 准备发布
            -> 人工确认
              -> 作品入库
                -> 定时采集指标
                  -> 数据复盘
                    -> 反哺选题
```

## 已实现功能

### 选题库

管理所有内容灵感与候选选题。支持 CRUD、状态机流转（idea → evaluating → approved → drafting → ready_to_publish → published → archived）、批准和归档。

### 文案工作台

同一个选题可以生成多个文案版本：小红书图文版、微博短文版、X thread 版、公众号长文版、知乎回答版。

### 发布流程

发布默认分为两段：准备发布、人工确认。系统打开平台发布页、填充内容、上传图片、填充标签后，**默认停在最终发布按钮前**。

### 作品监控

发布后定时采集浏览量、点赞数、收藏数、评论数、转发数、粉丝变化等。所有指标保存快照，形成时间序列。采集间隔：30 分钟。

### 对标博主追踪

追踪目标博主的粉丝数、近期作品、爆款作品、更新频率、高互动主题。支持 URL 自动解析（主页+作品链接→主页地址）、主页指标时间序列快照、作品互动时间序列快照、作品去重、完整文案存储。采集间隔：120 分钟。

注意：对标模块用于学习选题和结构，不用于复制内容。

### 热点发现

全网热点采集（7 平台热榜 + 关键词搜索）、AI 分类评分（OpenAI-compatible LLM）、自动创建选题（基于分类配置和分数阈值）、分类管理和关键词管理。采集间隔：150 分钟。

### AI 数据复盘

`POST /api/ai/review/post-performance` — 基于指标时间序列为单个已发布作品提供 AI 趋势分析和运营建议。输入 `published_post_id`，输出趋势判断（rising/declining/stable）、异常点识别和运营建议。结果不持久化，快照不足时返回 `insufficient_data`。`ReviewAgent` 封装 LLM 调用，`ReviewService` 负责业务编排。

### Dashboard

| 视图 | 状态 | 说明 |
|------|------|------|
| 今日总览 | 已实现 | 选题/文案/发布/指标汇总卡片 |
| 热点发现 | 已实现 | TrendingDiscovery 页面 |
| 对标博主 | 已实现 | CreatorsDashboard 监控看板 |
| 选题池 | 未实现 | 当前使用通用 Workspace 组件 |
| 文案工作台 | 未实现 | 当前使用通用 Workspace 组件 |
| 发布队列 | 未实现 | 当前使用通用 Workspace 组件 |
| 数据复盘 | 未实现 | 当前使用通用 Workspace 组件 |

## 未实现功能

### AI 内容能力

- `POST /api/ai/topics/generate` — AI 选题生成
- `POST /api/ai/copywriting/generate` — AI 文案生成
- `POST /api/ai/copywriting/rewrite-for-platform` — 平台改写

API 路由已预留，Agent 类仅有骨架（`packages/agents/` 中为 `AgentNotImplementedError`）。`ReviewAgent` 已实现，可作为后续 Agent class 的参考模式。

### 前端子视图

选题池、文案工作台、发布队列、数据复盘需要独立页面替代 Workspace 通用组件。

### 其他

- 账号/平台管理 CRUD（当前仅有读取端点）
- PublishedPost 自动创建（当前仅手动 API）

## 路线图

| Phase | 内容 | 状态 |
|-------|------|------|
| 0 | 骨架与约束 | done |
| 1 | 业务基础（选题、文案、发布任务） | done |
| 2 | browser-bridge 集成 | done |
| 3 | 监控与快照（指标采集、对标博主） | done |
| 4 | Dashboard（总览、热点、对标） | done |
| 5 | 热点发现（全网热榜、AI 评分） | done |
| 6 | AI 内容能力 | pending |
| 7 | 扩展能力（更多平台、评论分析、爆款归因） | pending |
