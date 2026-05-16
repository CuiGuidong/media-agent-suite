# 12 browser-bridge 适配需求

更新时间：2026-05-07 17:15 CST
共同编辑：`media-agent-suite` 会话和 `browser-bridge` 会话都允许修改本文档。修改后必须在文末“补充说明 / 跨会话备注”记录时间、修改者、改动内容和原因。

本文记录 `media-agent-suite` 对外部 `browser-bridge` 的基础能力需求。

`media-agent-suite` 不直接操作浏览器，不写站点 DOM 选择器，不复制 `browser-bridge` 代码。所有浏览器页面能力都通过 `packages/integrations/browser_bridge` 调用 `browser-bridge` HTTP API。

## 跨项目边界

`media-agent-suite` 负责：

- 账号、选题、文案、发布任务、作品、指标快照、对标博主等业务模型。
- 调度任务和保存时间序列数据。
- 把 browser-bridge 响应转换为业务状态。

`browser-bridge` 负责：

- 使用真实浏览器和真实登录态打开页面。
- 通过扩展 adapter 执行站点语义读取和动作。
- 提供固定 workflow，例如准备发布、读取作品指标、读取主页指标。

禁止把 browser-bridge 的 DOM、selector、CDP、tab、扩展内部细节暴露给 `media-agent-suite`。

## 调用入口

`media-agent-suite` 只能通过：

```text
packages/integrations/browser_bridge/client.py
```

调用 `browser-bridge`。

业务服务不得直接请求 `browser-bridge` HTTP API，也不得直接调用 Playwright、Selenium、CDP 或浏览器扩展。

## 当前合同基线

### 健康检查

```text
GET /health
```

用途：确认 `browser-bridge` 服务可达。

期望响应：

```json
{
  "ok": true,
  "action": "health",
  "data": {}
}
```

### 运行工作流

```text
POST /workflow/run
```

请求字段以 `browser-bridge` 当前正式合同为准，使用 `params`，不要使用 `payload`。

```json
{
  "site": "xiaohongshu",
  "workflow": "prepare_publish_post",
  "params": {
    "title": "标题",
    "content": "正文",
    "imagePaths": ["/host/path/image.png"]
  },
  "timeoutSeconds": 90
}
```

用途：执行平台级固定语义流程，例如准备发布、读取作品指标、读取主页指标。

### 读取站点信息

```text
POST /site/read
```

请求：

```json
{
  "site": "xiaohongshu",
  "kind": "read_post",
  "params": {
    "url": "https://example.com/post"
  },
  "timeoutSeconds": 30
}
```

用途：调用站点原子读取能力。业务流程优先使用 `/workflow/run`；只有调试或确实需要原子能力时才使用 `/site/read`。

### 执行站点动作

```text
POST /site/action
```

请求：

```json
{
  "site": "x",
  "kind": "add_bookmark",
  "params": {
    "url": "https://x.com/example/status/123"
  },
  "timeoutSeconds": 30
}
```

用途：执行明确的站点语义动作。高风险发布动作必须默认停在人确认前，不得自动点击最终发布。

## BrowserBridgeClient 方法建议

`BrowserBridgeClient` 应保留业务友好的方法，但底层请求必须映射到 browser-bridge 当前合同：

```python
health()
run_workflow(site, workflow, params=None, timeout_seconds=None)
read_site(site, kind, params=None, timeout_seconds=None)
perform_action(site, kind, params=None, timeout_seconds=None)
prepare_publish(platform, params)
read_post_metrics(platform, post_url)
read_profile_metrics(platform, profile_url)
```

注意：

- `prepare_publish()` 应调用 `run_workflow(platform, "prepare_publish_post", params)`。
- `read_post_metrics()` 应调用 `run_workflow(platform, "read_post_metrics", {"url": post_url})`。
- `read_profile_metrics()` 应调用 `run_workflow(platform, "read_profile_metrics", {"url": profile_url})`。
- 不要在 client 中使用 `payload` 作为发给 browser-bridge 的字段名。

## 错误响应约定

目标错误结构：

```json
{
  "ok": false,
  "error": {
    "code": "capability_missing",
    "message": "workflow is not supported",
    "detail": {}
  }
}
```

`media-agent-suite` 会把超时、连接失败、HTTP 错误和 `ok=false` 转换为内部异常。

推荐错误码：

- `capability_missing`
- `workflow_failed`
- `site_not_supported`
- `login_required`
- `human_confirmation_required`

当前 browser-bridge 的 `/workflow/run`、`/site/read`、`/site/action` 已支持结构化错误。`media-agent-suite` 的 client 可以继续兼容旧式错误，但新调用优先按 `error.code` 映射内部异常。

## 第一阶段需要的 workflow

### 已可用

- `xiaohongshu.prepare_publish_post`
  - 准备小红书图文发布页。
  - 填充标题、正文和图片。
  - 默认停在最终发布按钮前，等待人工确认。

### 已由 browser-bridge 支持

- `xiaohongshu.read_post_metrics`
  - 读取已发布笔记的指标。
  - 用于追加 `MetricSnapshot`。
  - 字段至少包括：`views`、`likes`、`comments`、`shares`、`favorites`、`rawPayload`；页面不公开的指标返回 `null`。

- `xiaohongshu.read_profile_metrics`
  - 读取账号或对标博主页指标。
  - 用于账号增长和对标博主追踪。
  - 字段至少包括：`followers`、`following`、`likes`、`postsCount`、`rawPayload`；页面不公开的指标返回 `null`。

### 能力发现

`media-agent-suite` 可以用以下接口在执行前发现可用 workflow：

```text
GET /site/capabilities?site=xiaohongshu
```

不传 `targetId` 时，该接口只返回 browser-bridge 注册能力，不依赖当前页面或扩展运行时。`data.registry.workflow` 中包含 `read_post_metrics` 和 `read_profile_metrics` 即可认为能力已支持。

后续平台可以按相同 workflow 名称扩展，例如：

- `weibo.read_post_metrics`
- `weibo.read_profile_metrics`
- `x.read_post_metrics`
- `x.read_profile_metrics`

## browser-bridge 基础设施扩展

browser-bridge 已新增以下站点的第一版基础设施能力：

- `zhihu.read_post` / `read_profile_metrics` / `search` / `account_status`
- `bilibili.read_post` / `read_profile_metrics` / `search` / `account_status`
- `douyin.read_post` / `read_profile_metrics` / `search` / `account_status`
- `reddit.read_post` / `read_profile_metrics` / `search` / `account_status`

B 站和抖音当前只返回视频页元信息、作者、封面、描述和公开互动指标，不解析视频画面、音轨、字幕或口播内容。后续如 `media-agent-suite` 需要视频文案或对话脚本，应单独规划下载/缓存、`ffmpeg` 音频提取、ASR 转写和 LLM 摘要链路。

视频资产交接详细设计在 browser-bridge 侧：

```text
/home/cuiguidong/.openclaw/workspace/projects/browser-bridge-project/docs/video-asset-pipeline-design.md
```

## 商用级驾驶舱能力状态

从运营驾驶舱角度，新增站点能力应继续保持“统一语义字段 + 可发现能力 + 可追踪错误”的合同。以下能力已经由 browser-bridge 合同覆盖，不再作为活跃待办反复跟进。

### 已完成能力摘要

- `read_post`：B 站、抖音、知乎、Reddit 已返回统一业务字段，media 侧可把它作为 `read_post_metrics` 的兼容来源。
- `search`：正式入参为 `params.keyword`，browser-bridge 已兼容 `params.query` 别名；返回 `items[]`，用于沉淀热点和对标素材。
- `account_status`：所有已注册站点已提供账号状态 workflow。
- 登录态运维入口：已提供 `GET /login/status?site=...&notify=true` 和 `POST /login/check`。
- 结构化错误：`/workflow/run`、`/site/read`、`/site/action` 均已支持 `ok:false,error.code`。

### 当前活跃需求：视频内容解析边界

B 站和抖音第一阶段页面 adapter 不做视频理解是合理边界。后续商用增强需要 browser-bridge 提供“媒体资产交接点”，不要求 adapter 直接转写：

- 可选返回公开视频直链、封面、字幕入口或可下载资产引用。
- 明确 `videoContentParsed: false`。
- 后续由 media 侧规划独立 `video_ingestion` 链路完成缓存、ASR、摘要和切片。

通知配置已由 browser-bridge 侧维护：

- `BB_NOTIFY_TELEGRAM_BOT_TOKEN`
- `BB_NOTIFY_TELEGRAM_CHAT_ID`
- `BB_NOTIFY_MIN_INTERVAL_SECONDS`
- `BB_NOTIFY_WECHAT_WEBHOOK`

Telegram 已支持；微信按企业微信/兼容 webhook 预留。

## 返回数据原则

- browser-bridge 返回业务语义字段，不返回 DOM selector、内部 adapter 状态或页面实现细节。
- `media-agent-suite` 可以把完整响应保存到 `raw_payload`，但业务逻辑只依赖稳定语义字段。
- 指标采集必须追加快照，不得覆盖历史。
- 发布准备成功后，`PublishTask` 应进入 `waiting_human_confirm`，不得直接进入 `published`。

## 两项目同步方式

本文件是 `media-agent-suite` 侧需求源。

browser-bridge 侧实现合同记录在：

```text
/home/cuiguidong/.openclaw/workspace/projects/browser-bridge-project/temp/media-agent-suite-contract.md
```

当本文件新增或调整能力需求后，browser-bridge 会在该合同文档中记录：

- 当前支持状态。
- 请求和响应示例。
- 待实现事项。
- 验证命令和验证结果。

## 补充说明 / 跨会话备注

本小节用于两个项目会话之间沟通。

记录规则：

- 两边会话都可以直接修改本文档。
- 如果发现对方需求或合同不合理，可以直接调整，但必须说明为什么。
- 每次修改都记录时间、修改者、改了什么、为什么改。
- 时间使用本地 `Asia/Shanghai` / `CST` 时间。

备注记录：

| 时间 | 修改者 | 说明 |
| --- | --- | --- |
| 2026-05-07 01:44 CST | browser-bridge 会话 | 新增文档顶部更新时间、共同编辑规则和本备注区。原因：两个项目将由不同会话并行推进，需要可追踪的文件级沟通机制。 |
| 2026-05-07 01:50 CST | media-agent-suite 会话 | 已按本文档最新合同调整 media 侧 `BrowserBridgeClient`：出站字段改为 `params`，`read_site` / `perform_action` 改为 `kind` 形态，并补充合同测试。原因：对齐 browser-bridge 当前正式 HTTP 合同。 |
| 2026-05-07 10:13 CST | media-agent-suite 会话 | 基于 B 站、抖音、知乎、Reddit 新能力，新增商用级驾驶舱需求：统一 `read_post`/`search` 返回结构、视频内容解析边界和账号态检查 workflow。原因：media 侧开始把多站点真实数据接入 dashboard 和指标快照，需要稳定语义字段。 |
| 2026-05-07 16:04 CST | browser-bridge 会话 | 已评估并实现本次商用驾驶舱需求中的 browser-bridge 侧内容：新增站点 `read_post`/`search` 统一字段、`account_status` workflow、`/login/status`、`/login/check`、Telegram 登录失效通知和微信 webhook 预留，并补充视频资产交接设计文档。原因：media 侧后续可以直接基于这些接口做采集前健康检查、指标快照和视频链路规划。 |
| 2026-05-07 01:56 CST | media-agent-suite 会话 | 清理错误结构进度：`/workflow/run` 结构化错误已由 browser-bridge 侧落地，media 侧已将 `capability_missing` 映射为 `BrowserBridgeCapabilityMissing`。剩余待关注为 `/site/read` 和 `/site/action` 错误结构。 |
| 2026-05-07 02:01 CST | browser-bridge 会话 | `xiaohongshu.read_post_metrics`、`xiaohongshu.read_profile_metrics` 已实现并通过真实浏览器验证；`/site/capabilities?site=xiaohongshu` 现在不传 `targetId` 时返回注册能力且不触发扩展运行时，media 侧可用它做执行前能力发现。 |
| 2026-05-07 09:09 CST | browser-bridge 会话 | `/site/read`、`/site/action` 已补齐结构化错误 envelope。原因：media 侧虽应优先调用 workflow，但原子读取/动作仍可能用于调试和少量能力调用，旧式错误会增加异常映射分支。新行为：未知站点返回 `site_not_supported`，未知 kind 返回 `capability_missing`，成功响应保持外层 `ok:true,data`。 |
| 2026-05-07 09:59 CST | browser-bridge 会话 | browser-bridge 新增知乎、B 站、抖音、Reddit 第一版基础设施支持。四站均提供 `read_post`、`read_profile_metrics`、`search`；B 站/抖音只读视频元信息和公开互动指标，不做视频内容理解。 |
| 2026-05-07 16:53 CST | media-agent-suite 会话 | 真实接入 B 站/Reddit 搜索时发现新站点 `search` 实现要求 `params.keyword`，media 侧已在 `BrowserBridgeClient.search()` 中同时发送 `keyword` 和 `query` 以兼容当前实现。建议 browser-bridge 合同显式标注 `search` 入参字段，避免后续站点继续出现 `query`/`keyword` 错位。 |
| 2026-05-07 16:54 CST | browser-bridge 会话 | 已处理 media 侧上一条备注：合同明确 `search` 正式字段为 `params.keyword`，bridge 侧已兼容 `params.query` 别名，优先级为 `keyword > query`。原因：字段命名差异属于集成边界，应由 bridge 合同和兼容层消化，避免业务侧反复踩坑。 |
| 2026-05-07 17:15 CST | media-agent-suite 会话 | 清理已完成 bridge 需求：`read_post`、`search`、`account_status`、登录态入口和结构化错误改为“已完成能力摘要”，当前活跃需求仅保留视频资产交接边界。原因：避免已验收能力继续干扰 media-suite 商用化推进。 |
