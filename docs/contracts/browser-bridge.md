# BrowserBridge 调用合同

## 调用入口

所有调用集中在：

```text
packages/integrations/browser_bridge/client.py
```

## 预期方法

```python
health()
run_workflow(site, workflow, params=None, timeout_seconds=None)
read_site(site, kind, params=None, timeout_seconds=None)
perform_action(site, kind, params=None, timeout_seconds=None)
prepare_publish(platform, params)
read_post_metrics(platform, post_url)
read_profile_metrics(platform, profile_url)
```

对 browser-bridge 发出的请求字段使用 `params`，不得使用旧的 `payload` 字段。
`/site/read` 和 `/site/action` 使用 `kind` 表示站点原子能力。

## 错误处理

Client 必须将外部错误转换为本项目内部异常：

| 异常 | 含义 |
|------|------|
| `BrowserBridgeUnavailable` | browser-bridge 服务不可达 |
| `BrowserBridgeTimeout` | 请求超时 |
| `BrowserBridgeWorkflowError` | 工作流执行失败 |
| `BrowserBridgeCapabilityMissing` | browser-bridge 暂未支持该能力 |

如果 browser-bridge 暂未支持某能力，返回明确错误，不得绕过边界实现。

## 外部依赖信息

- 本地路径：`/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project`
- GitHub：`https://github.com/CuiGuidong/browser-bridge`
- 默认端口：17777

如需理解浏览器执行能力、站点 adapter、workflow 或 API，请阅读 browser-bridge 项目的 README、docs 和代码。
