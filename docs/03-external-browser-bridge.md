# 03 外部依赖 browser-bridge

## 1. 定位

`browser-bridge` 是外部浏览器桥接基础设施。

它负责让 AI Agent 通过 HTTP API 使用真实浏览器、真实登录态和浏览器扩展完成页面读取与操作。

本项目不内置 browser-bridge。

## 2. 路径

本地路径：

```text
/home/cuiguidong/.openclaw/workspace/projects/browser-bridge-project
```

GitHub：

```text
https://github.com/CuiGuidong/browser-bridge
```

## 3. 本项目如何使用

本项目通过：

```text
packages/integrations/browser_bridge/
```

封装所有对 browser-bridge 的访问。

配置项：

```env
BROWSER_BRIDGE_BASE_URL=http://127.0.0.1:18789
BROWSER_BRIDGE_LOCAL_PATH=/home/cuiguidong/.openclaw/workspace/projects/browser-bridge-project
BROWSER_BRIDGE_REPO_URL=https://github.com/CuiGuidong/browser-bridge
```

## 4. 什么时候需要读 browser-bridge

当 Agent 需要确认以下问题时，才需要去读 browser-bridge：某个平台是否支持某个 workflow、`/workflow/run` 的请求结构、`/site/read` 的返回结构、某个平台 adapter 支持哪些 action、小红书准备发布的参数格式等。

## 5. 禁止事项

不要在本项目中复制 browser-bridge 代码、复制站点 adapter、复制 DOM 选择器、直接操作 CDP、直接启动浏览器或直接读取网页 DOM。
