# 对标博主监控看板设计

日期：2026-05-21
状态：待实现

## 背景

当前对标博主功能是原型级实现：创建表单占据半页、平台需手动选择、不存储主页指标、不追踪作品互动变化、前端只是简单列表。需要重构为商用级监控看板。

## 目标

1. 添加对标博主：粘贴任意链接（主页或作品），系统自动识别平台、解析主页、回填信息
2. 监控看板：聚焦式布局，顶部博主横条切换，下方展示完整数据面板
3. 时间序列追踪：主页指标和作品互动都做快照，支持趋势分析
4. 完整内容记录：存储作品标题、完整文案正文、内容类型
5. 平台动态指标：不同平台展示各自特有指标（B站投币、小红书收藏等）
6. 自动持续采集：Worker 定时采集，前端仅支持单个手动刷新

## 数据模型

### 新增表：creator_profile_snapshots

主页级指标时间序列，对标 MetricSnapshot 的设计思路。

```sql
CREATE TABLE creator_profile_snapshots (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  creator_watch_id  INT NOT NULL,
  collected_at      DATETIME NOT NULL,
  followers         INT NULL,
  following         INT NULL,
  total_likes       INT NULL,
  posts_count       INT NULL,
  raw_payload       JSON NULL,
  INDEX idx_cps_watch_collected (creator_watch_id, collected_at),
  FOREIGN KEY (creator_watch_id) REFERENCES creator_watch(id)
);
```

### 新增表：creator_post_snapshots

单篇作品互动指标时间序列。

```sql
CREATE TABLE creator_post_snapshots (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  creator_post_id  INT NOT NULL,
  collected_at     DATETIME NOT NULL,
  views            INT NULL,
  likes            INT NULL,
  comments         INT NULL,
  shares           INT NULL,
  favorites        INT NULL,
  raw_payload      JSON NULL,
  INDEX idx_cpss_post_collected (creator_post_id, collected_at),
  FOREIGN KEY (creator_post_id) REFERENCES creator_posts(id)
);
```

### 变更表：creator_watch（新增字段）

```sql
ALTER TABLE creator_watch
  ADD COLUMN avatar_url   VARCHAR(1024) NULL AFTER nickname,
  ADD COLUMN bio          TEXT NULL AFTER avatar_url,
  ADD COLUMN followers    INT NULL AFTER bio,
  ADD COLUMN following    INT NULL AFTER followers,
  ADD COLUMN total_likes  INT NULL AFTER following,
  ADD COLUMN created_at   DATETIME DEFAULT CURRENT_TIMESTAMP AFTER last_collected_at;
```

followers / following / total_likes 是反范式字段，每次采集时从最新快照同步，用于列表和横条快速展示。

### 变更表：creator_posts（新增字段）

```sql
ALTER TABLE creator_posts
  ADD COLUMN content_type  VARCHAR(32) DEFAULT 'text' AFTER body_excerpt,
  ADD COLUMN body_full     TEXT NULL AFTER content_type,
  ADD COLUMN collected_at  DATETIME DEFAULT CURRENT_TIMESTAMP AFTER raw_payload;
```

content_type 取值：text / image / video / mixed。
body_excerpt 保留为摘要（列表快速展示），body_full 存完整正文（详情页展开）。

## 平台动态指标

不同平台在快照 raw_payload 中携带各自特有字段，前端根据 platform_code 动态渲染。

### 主页指标映射

| 平台 | 标准指标 | 平台特有 |
|------|---------|---------|
| 通用 | followers, following, total_likes, posts_count | — |
| 小红书 | ↑ | 收藏数（从 raw_payload 提取） |
| B站 | ↑ | 投币数、播放数（raw_payload.coins, raw_payload.totalViews） |
| 抖音 | ↑ | 作品总播放（raw_payload.totalViews） |
| 微博 | ↑ | 微博数（即 posts_count） |
| X | ↑ | — |
| 知乎 | ↑ | 获赞（同 total_likes）、知乎盐值等 |
| Reddit | ↑ | post karma、comment karma |

### 作品指标映射

| 平台 | 标准指标 | 平台特有 |
|------|---------|---------|
| 通用 | views, likes, comments, shares, favorites | — |
| 小红书 | ↑ | 收藏数（favorites，标准字段已覆盖） |
| B站 | ↑ | 投币（raw_payload.coins）、弹幕（raw_payload.danmaku）、收藏 |
| 抖音 | ↑ | 分享（shares，标准字段已覆盖） |
| 微博 | ↑ | 转发（shares）、点赞 |
| X | ↑ | retweets（shares）、bookmarks（raw_payload.bookmarks） |
| 知乎 | ↑ | 赞同数（likes）、评论 |
| Reddit | ↑ | upvotes（likes）、comments |

前端渲染逻辑：始终展示标准指标栏位，平台特有指标作为额外栏位追加，数据为 null 时隐藏该栏位。

## API 设计

### 新增端点

```
POST /api/creators/resolve-url
Body: { "url": "https://..." }
Response: {
  platform_code, profile_url, nickname, avatar_url, bio,
  followers, following, total_likes, posts_count
}

GET  /api/creators/{id}/snapshots
Response: CreatorProfileSnapshot[]

PATCH  /api/creators/{id}
Body: { nickname?, reason?, tags?, status? }

DELETE /api/creators/{id}
```

### 变更端点

```
GET /api/creators
  → 返回值增加 avatar_url, bio, followers, following, total_likes, created_at

POST /api/creators
  → 创建后自动：
    1. 创建第一条 CreatorProfileSnapshot
    2. 拉取近期作品入库（含 body_full, content_type）
    3. 为每篇新作品创建第一条 CreatorPostSnapshot

POST /api/creators/{id}/collect
  → 重构为：
    1. 调 read_profile_metrics → 追加 CreatorProfileSnapshot
    2. 同步反范式字段到 CreatorWatch
    3. 拉取 recentPosts → 去重 → 新作品入库 → 全部追加 CreatorPostSnapshot
    4. 更新 last_collected_at

GET /api/creators/{id}/posts
  → 返回值增加 body_full, content_type, collected_at
  → 支持分页参数 page/size
```

### resolve-url 后端逻辑

```
1. platform_code = detect_platform(url)
   正则匹配：xiaohongshu.com, bilibili.com, douyin.com,
   zhihu.com, weibo.com, x.com/twitter.com, reddit.com

2. url_type = detect_url_type(url, platform_code)
   各平台正则区分主页 URL 和作品 URL
   - 小红书: /user/profile/ → 主页, /explore/ 或 /discovery/item/ → 作品
   - B站: /space.bilibili.com/ → 主页, /video/ → 作品
   - 抖音: /user/ → 主页, /video/ → 作品
   - X: /{handle} → 主页, /status/ → 作品
   - 微博: /{uid} (数字) → 主页, /{uid}/{mid} → 作品
   - 知乎: /people/ → 主页, /p/ → 作品/回答
   - Reddit: /user/ → 主页, /r/.../comments/ → 作品

3. 若主页 URL → profile_url = url

4. 若作品 URL →
   browser_bridge.read_post(platform, url)
   → profile_url = response.content.author.profileUrl
   → 若 null → 返回 422，附带已识别的 platform_code 和建议

5. browser_bridge.read_profile_metrics(platform, profile_url)
   → 提取 nickname, avatar_url, bio, followers, following, total_likes, posts_count

6. 返回解析结果
```

## Worker 采集流程

重构 `collect_creator_watch_targets`：

```
对每个 active 的 CreatorWatch（按 last_collected_at 升序）：
  try:
    collect_watch(watch.id)
  except Exception:
    logger.exception("Failed to collect creator %d", watch.id)
    # 隔离错误，继续下一个
  sleep(random.uniform(3, 8))
```

## 前端设计

### 组件结构

```
apps/dashboard/src/
  pages/
    CreatorsDashboard.tsx
  components/
    creators/
      CreatorRail.tsx
      CreatorSpotlight.tsx
      AddCreatorModal.tsx
      MetricsSummaryCards.tsx
      FollowerGrowthChart.tsx
      PostEngagementChart.tsx
      CreatorPostsTable.tsx
```

### 页面布局

```
┌─────────────────────────────────────────────────────────────┐
│ CreatorRail: [搜索] [排序▾] [平台▾] [+添加]                 │
│ ◉ 张三 12.3万 ▲+320 | ○ 李四 45万 ▲+1.2k | ○ ...           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│ CreatorSpotlight (聚焦当前选中博主):                         │
│                                                             │
│ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────────┐│
│ │粉丝   │ │关注   │ │获赞   │ │笔记   │ │互动率 │ │平台特有   ││
│ │12.3万 │ │356   │ │89万  │ │234  │ │4.2% │ │投币/收藏等││
│ │▲+320 │ │      │ │▲+1.2k│ │+3   │ │▲+0.3│ │动态渲染   ││
│ └──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └──────────┘│
│                                                             │
│ ┌─────────────────────┐ ┌─────────────────────┐           │
│ │ FollowerGrowthChart │ │ PostEngagementChart │           │
│ │ 粉丝增长 (AreaChart) │ │ 作品互动 (BarChart)  │           │
│ └─────────────────────┘ └─────────────────────┘           │
│                                                             │
│ 近期作品                                    [手动刷新]       │
│ ┌──────┬──────┬────────┬──────┬──────┬──────┬──────┐      │
│ │标题   │类型  │发布时间 │浏览   │点赞  │评论  │趋势  │      │
│ │(可点击│      │        │      │      │      │      │      │
│ │跳转)  │      │        │      │      │      │      │      │
│ └──────┴──────┴────────┴──────┴──────┴──────┴──────┘      │
│                                                             │
│ 标题列：点击展开查看完整文案 (body_full)                      │
│ 标题旁：外链图标，点击跳转到原作品页面                        │
│ 平台特有指标作为额外列追加（B站:投币/弹幕，X:转发等）         │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### CreatorRail 交互

- 水平滚动，每个博主条：头像 + 昵称 + 平台 icon + 粉丝数 + 最近变化
- 点击切换聚焦，下方内容区 fade 过渡 (200ms)
- 搜索即时过滤（昵称、标签模糊匹配）
- 排序：最新动态 / 粉丝量高→低 / 最近添加
- 平台筛选下拉
- 只显示 active 状态博主

### AddCreatorModal 交互

- 用户粘贴 URL → 点「解析」→ 调 resolve-url
- 解析成功后展示：头像、昵称、简介、核心指标
- 用户可选填备注和标签
- 点「确认添加」→ 调 POST /api/creators → 关闭 → 新博主自动聚焦
- 解析失败（如作品页无法提取 profileUrl）→ 提示用户手动粘贴主页链接

### 指标卡片动态渲染

根据 platform_code 决定额外指标：

```typescript
const PLATFORM_EXTRA_METRICS: Record<string, { key: string; label: string; path: string }[]> = {
  bilibili: [
    { key: 'coins', label: '投币', path: 'raw_payload.coins' },
    { key: 'totalViews', label: '总播放', path: 'raw_payload.totalViews' },
  ],
  xiaohongshu: [
    { key: 'collected', label: '收藏', path: 'raw_payload.collected' },
  ],
  douyin: [
    { key: 'totalViews', label: '总播放', path: 'raw_payload.totalViews' },
  ],
  reddit: [
    { key: 'postKarma', label: 'Post Karma', path: 'raw_payload.postKarma' },
    { key: 'commentKarma', label: 'Comment Karma', path: 'raw_payload.commentKarma' },
  ],
};
```

标准指标始终展示，平台特有指标按需追加，值为 null 时隐藏。

### 作品表格交互

- 标题列：点击展开/收起完整文案（body_full），展开状态下显示全部文案文本
- 标题旁有外链图标，点击新窗口跳转原作品页面（post_url）
- 类型列用 badge：图文 / 视频 / 文字 / 混合
- 平台特有指标列动态追加（B 站作品显示投币、弹幕；X 显示转发等）
- 手动刷新按钮：触发 collect，带 loading spinner，完成后刷新页面数据
- 分页：默认 20 条，"加载更多" 按钮

### 空状态

没有任何对标博主时，全屏居中显示引导：
"粘贴一个博主链接开始追踪" + 粘贴输入框（直接复用 AddCreatorModal 的解析流程）

## 实现范围

本次实现覆盖：
- 数据库：2 个新表 + 2 个表加字段 + Alembic 迁移
- 后端：resolve-url 端点、增强 create/collect 逻辑、快照存储、去重、错误隔离
- Worker：重构采集任务，错误隔离 + 限速
- 前端：完整替换 creators 视图，7 个组件 + 1 个页面
- 测试：新增端点和采集逻辑的测试

不在范围内：
- 图片/视频资产存储
- 对标博主 AI 分析（选题推荐、内容风格分析）
- 自动创建选题（对标博主的爆款 → 选题库）
- 批量导入对标博主
