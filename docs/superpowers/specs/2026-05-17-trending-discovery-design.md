# 热点发现功能设计

_日期: 2026-05-17_
_状态: 已批准_

## 1. 概述

基于 browser-bridge 已有的多平台搜索和热点榜单能力，实现「热点发现」功能：自动采集全网热点，AI 分类评分，帮助自媒体运营者快速发现高价值选题。

### 1.1 核心目标

- 覆盖 7 个自媒体相关平台的热点数据
- 双模式采集：平台热搜榜单 + 关键词定向搜索
- AI 自动分类、评分、摘要
- 与现有选题库无缝对接
- 控制 browser-bridge 调用频率，避免被平台判定为机器人

### 1.2 覆盖平台

| 平台 | 热点采集方式 | workflow |
|---|---|---|
| X (Twitter) | 趋势流 | `read_trending` |
| 微博 | 热搜榜 | `read_hot_search` |
| 知乎 | 热榜 | `search` (keyword: "热榜") |
| B站 | 热门排行榜 | `search` (keyword: "热门排行榜") |
| Reddit | 热门 | `search` (keyword: "popular today") |
| 小红书 | 首页推荐流 | `read_home` |
| 抖音 | 热门搜索 | `search` (keyword: "热门") |

排除财经、购物类平台（雪球、东方财富、1688、京东、淘宝等）。

## 2. 数据模型

### 2.1 trending_items — 热点条目表

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK AUTO_INCREMENT | 主键 |
| platform_code | VARCHAR(32) NOT NULL | 来源平台 |
| external_id | VARCHAR(255) | 平台原始 ID（去重用） |
| title | TEXT NOT NULL | 热点标题 |
| url | TEXT | 原始链接 |
| snippet | TEXT | 摘要/描述 |
| raw_data | JSON | browser-bridge 返回的原始数据 |
| mode | VARCHAR(16) NOT NULL DEFAULT 'global' | 采集模式: global / keyword |
| keyword | VARCHAR(128) | 关键词模式下的搜索词 |
| ai_category | VARCHAR(32) | AI 分类标签 |
| ai_score | FLOAT | AI 评分 0-100 |
| ai_summary | TEXT | AI 生成的一句话摘要 |
| topic_id | INT FK NULLABLE | 关联的选题 ID |
| collected_at | DATETIME NOT NULL | 采集时间 |
| created_at | DATETIME NOT NULL | 记录创建时间 |

索引：
- UNIQUE (platform_code, external_id) — 去重
- INDEX (ai_category, ai_score) — 分类查询 + 排序
- INDEX (mode, collected_at) — 模式筛选
- INDEX (collected_at) — 时间范围查询

### 2.2 trending_categories — 分类配置表

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK AUTO_INCREMENT | 主键 |
| name | VARCHAR(32) NOT NULL UNIQUE | 分类名称 |
| keywords | JSON | 辅助分类的关键词列表 |
| is_active | BOOL NOT NULL DEFAULT true | 是否启用 |
| auto_create_topic | BOOL NOT NULL DEFAULT false | 是否自动创建选题 |
| top_n | INT NOT NULL DEFAULT 3 | 每类自动推荐数量 |
| score_threshold | FLOAT NOT NULL DEFAULT 80.0 | 自动创建选题的最低分数 |

默认分类种子数据：

```python
DEFAULT_CATEGORIES = [
    {"name": "科技", "keywords": ["AI", "芯片", "编程", "互联网", "数码"]},
    {"name": "娱乐", "keywords": ["明星", "综艺", "电影", "音乐", "八卦"]},
    {"name": "生活", "keywords": ["穿搭", "美食", "旅行", "家居", "健康"]},
    {"name": "知识", "keywords": ["教育", "学习", "科普", "读书", "心理"]},
    {"name": "财经", "keywords": ["股票", "基金", "经济", "理财"]},
    {"name": "社会", "keywords": ["热点事件", "民生", "政策", "法律"]},
    {"name": "体育", "keywords": ["足球", "篮球", "赛事", "健身"]},
    {"name": "其他", "keywords": []},
]
```

### 2.3 trending_keywords — 关键词监控配置表

| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK AUTO_INCREMENT | 主键 |
| keyword | VARCHAR(128) NOT NULL UNIQUE | 搜索关键词 |
| is_active | BOOL NOT NULL DEFAULT true | 是否启用 |
| created_at | DATETIME NOT NULL | 创建时间 |

默认关键词种子数据：

```python
DEFAULT_KEYWORDS = [
    "AI",
    "自媒体",
    "短视频",
    "ChatGPT",
    "穿搭",
]
```

## 3. 采集与处理流程

### 3.1 Worker 定时任务

```
APScheduler Job: collect_trending
├── 触发间隔: 120-240 分钟（随机 jitter）
├── 执行流程:
│   ├── 1. 随机打乱平台顺序
│   ├── 2. 逐平台采集热点榜单（模式一）
│   │   ├── 每个平台间随机等待 3-8 秒
│   │   ├── X: run_workflow("read_trending") → items[]
│   │   ├── 微博: run_workflow("read_hot_search") → items[]
│   │   ├── 知乎: search("热榜") → items[]
│   │   ├── B站: search("热门排行榜") → items[]
│   │   ├── Reddit: search("popular today") → items[]
│   │   ├── 小红书: run_workflow("read_home") → items[]
│   │   └── 抖音: search("热门") → items[]
│   ├── 3. 遍历用户配置的关键词（模式二）
│   │   ├── 读取 trending_keywords (is_active=true)
│   │   └── 每个关键词在所有平台 search
│   ├── 4. 去重（platform_code + external_id）
│   ├── 5. 存入 trending_items 表
│   ├── 6. AI 批量处理
│   │   ├── 每批最多 10 条
│   │   ├── 分类: 从预设类别中选择
│   │   ├── 评分: 0-100，考虑热度、相关性、可操作性
│   │   └── 摘要: 一句话中文摘要
│   └── 7. 自动创建选题（如配置）
│       ├── 遍历 auto_create_topic=true 的分类
│       └── 对 ai_score >= threshold 的热点创建 Topic
└── 失败处理: 单平台失败不影响其他平台，记录日志
```

### 3.2 频率控制策略

- 基础间隔 120-240 分钟随机（APScheduler jitter）
- 平台间 3-8 秒随机等待
- 平台顺序每次随机打乱
- 单次采集总耗时约 1-2 分钟（7 平台 × ~10 秒）
- 每天总调用量：约 84 次（7 平台 × 6 次/天）

### 3.3 AI 处理 Prompt

```
你是一个自媒体内容分析师。请对以下热点内容进行分析：

对每个热点：
1. 分类：从 [科技, 娱乐, 生活, 知识, 财经, 社会, 体育, 其他] 中选择最匹配的类别
2. 评分：0-100 分，考虑：
   - 热度（关注度、讨论量）
   - 与自媒体运营的相关性
   - 可操作性（能否产出相关内容）
3. 摘要：一句话中文摘要，突出为什么这个热点值得自媒体人关注

输出 JSON 数组:
[{"category": "...", "score": 85, "summary": "..."}]
```

### 3.4 自动创建选题

当分类配置 `auto_create_topic=true` 且 `ai_score >= score_threshold` 时：

```python
Topic(
    title=hotspot.title,
    source="trending",
    source_url=hotspot.url,
    target_audience="自媒体受众",
    angle=hotspot.ai_summary,
    status="idea",  # 进入选题池待审批
)
```

创建后更新 `trending_items.topic_id` 建立关联。

## 4. API 设计

### 4.1 路由

```
GET    /api/trending                       # 热点列表（分页、筛选）
GET    /api/trending/{id}                  # 单条热点详情
POST   /api/trending/{id}/to-topic         # 将热点转为选题
POST   /api/trending/collect               # 手动触发采集

GET    /api/trending/categories            # 分类列表
PUT    /api/trending/categories/{id}       # 更新分类配置

GET    /api/trending/keywords              # 关键词列表
POST   /api/trending/keywords              # 添加关键词
DELETE /api/trending/keywords/{id}         # 删除关键词
```

### 4.2 查询参数

```
GET /api/trending
  ?mode=global|keyword     # 采集模式筛选
  &category=科技           # AI 分类筛选
  &platform=x              # 平台筛选
  &page=1                  # 页码
  &size=20                 # 每页数量
  &sort=score|collected_at # 排序字段
  &order=desc|asc          # 排序方向
```

### 4.3 响应格式

```json
{
  "items": [
    {
      "id": 1,
      "platform_code": "weibo",
      "title": "AI Agent 成为2026最热赛道",
      "url": "https://weibo.com/...",
      "snippet": "...",
      "mode": "global",
      "keyword": null,
      "ai_category": "科技",
      "ai_score": 95.0,
      "ai_summary": "多家科技公司发布Agent框架，自媒体可关注AI工具类内容",
      "topic_id": null,
      "collected_at": "2026-05-17T14:30:00"
    }
  ],
  "total": 150,
  "page": 1,
  "size": 20
}
```

## 5. 前端设计

### 5.1 页面布局

新增「热点发现」页面，包含两个 Tab：

**Tab 1: 全网热点**
- AI 分类筛选栏（全部/科技/娱乐/生活/知识/...）
- 热点卡片列表，每张卡片显示：标题、来源平台、AI 评分、AI 摘要、采集时间
- 操作按钮：查看详情、加入选题池
- 分页

**Tab 2: 关键词监控**
- 关键词管理栏（已有关键词标签 + 添加按钮）
- 按关键词分组展示采集结果
- 每组内按平台展示，包含评分和摘要
- 操作按钮：查看详情、加入选题池

**底部状态栏（两个 Tab 共享）**
- 上次采集时间
- 下次预计采集时间（范围）
- 各平台连接状态（绿/红/灰）
- 「立即采集」按钮

### 5.2 导航

在 Dashboard 侧边栏新增「热点发现」菜单项，图标使用火焰或趋势图标。

## 6. 文件结构

```
packages/
├── core/
│   └── trending/
│       ├── __init__.py
│       ├── service.py          # 热点业务逻辑
│       └── ai_processor.py     # AI 分类/评分/摘要
├── storage/
│   ├── models.py               # 新增 3 个 SQLAlchemy Model
│   └── repositories.py         # 新增 TrendingRepository
apps/
├── api/
│   ├── main.py                 # 注册新路由
│   └── routes/
│       └── trending.py         # 热点 API 路由
├── worker/
│   └── jobs/
│       └── trending_collector.py  # 采集定时任务
└── dashboard/
    └── src/
        ├── pages/
        │   └── TrendingDiscovery.tsx  # 热点发现页面
        └── lib/
            └── api.ts                 # 新增 trending API 调用
alembic/versions/
    └── xxx_add_trending_tables.py     # 数据库迁移
```

## 7. 与现有系统的关系

- `trending_items` 独立存在，通过 `topic_id` 可选关联到 `topics`
- 热点→选题的转换通过 API 端点 `/api/trending/{id}/to-topic` 完成
- 自动创建选题走现有的 Topic 创建流程（状态为 `idea`）
- Worker 任务与现有 `collect_due_post_metrics` 和 `collect_creator_watch_targets` 并行运行
- AI 处理复用现有的 LLM 配置（`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`）

## 8. 约束与边界

- 不直接操作浏览器，所有采集通过 browser-bridge HTTP API
- browser-bridge 调用频率受控（随机间隔 + 平台间等待）
- 热点数据保留 7 天，过期自动清理（可通过配置调整）
- AI 分类依赖 LLM 服务，不可用时降级为「未分类」
- 不对热点内容做价值判断的最终决策，仅提供参考评分
