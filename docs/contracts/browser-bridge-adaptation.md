# browser-bridge 适配需求

本文档记录 media-agent-suite 对 browser-bridge 的能力需求，供跨项目协作使用。

browser-bridge 侧维护实现合同：
`/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project/docs/contracts/media-agent-suite-contract.md`

## 协作方式

跨会话或跨 Agent 沟通使用 issue-like 条目。每个活跃需求必须包含：状态、优先级、业务场景、问题描述、期望合同、边界说明和验收方式。

如果缺失能力属于 browser-bridge 基座能力，本项目不得绕过 `BrowserBridgeClient` 自行操作浏览器、书写 DOM selector 或调用第三方平台 API；只能记录需求、等待交付，或在业务层返回明确的能力缺失提示。

## 当前活跃需求

（暂无活跃需求）

## 已完成能力摘要

| 能力 | 说明 | 验收时间 |
|------|------|---------|
| 7 平台热榜读取 | B站/小红书/抖音/知乎/微博/X/Reddit 热榜数据 | 2026-05-17 |
| 关键词搜索 | 指定平台关键词搜索返回结果列表 | 2026-05-17 |
| 准备发布 | 小红书图文发布页填充+图片上传 | 2026-05-16 |
| 主页指标读取 | 读取对标博主主页粉丝/关注/获赞/作品数 | 2026-05-21 |
| 作品列表读取 | 读取对标博主近期作品列表含互动数据 | 2026-05-21 |
| URL 解析 | 从作品链接或主页链接识别平台并解析主页地址 | 2026-05-21 |

## 补充说明 / 跨会话备注

| 时间 | 修改者 | 改动 | 原因 |
|------|--------|------|------|
| 2026-05-17 | media-agent-suite | 创建文档，记录热点发现所需的 browser-bridge 能力需求 | T011 热点发现功能开发 |
| 2026-05-21 | media-agent-suite | 新增对标博主相关能力需求 | T012 对标博主商用升级 |
| 2026-05-22 | media-agent-suite | 迁移自 docs/12-browser-bridge-adaptation-needs.md，路径变更为 docs/contracts/ | 文档框架重构 |
| 2026-05-24 | media-agent-suite | 将 browser-bridge 侧合同路径改为 docs/contracts/media-agent-suite-contract.md，并明确 issue-like 协作方式 | 避免跨会话协作依赖被忽略的 temp 目录 |
