import asyncio

import httpx
import pytest

from packages.integrations.browser_bridge import client as browser_bridge_client
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.integrations.browser_bridge.errors import (
    BrowserBridgeCapabilityMissing,
    BrowserBridgeTimeout,
    BrowserBridgeUnavailable,
    BrowserBridgeWorkflowError,
)


def test_browser_bridge_client_methods_exist() -> None:
    client = BrowserBridgeClient("http://127.0.0.1:18789")
    assert hasattr(client, "health")
    assert hasattr(client, "get_capabilities")
    assert hasattr(client, "run_workflow")
    assert hasattr(client, "read_post")
    assert hasattr(client, "search")
    assert hasattr(client, "prepare_publish")
    assert hasattr(client, "read_post_metrics")
    assert hasattr(client, "read_profile_metrics")


def test_run_workflow_uses_params_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[dict[str, object]] = []

    def return_success(method: str, url: str, **kwargs: object) -> httpx.Response:
        requests.append({"method": method, "url": url, **kwargs})
        return httpx.Response(200, json={"ok": True}, request=httpx.Request(method, url))

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_success))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    asyncio.run(
        client.run_workflow(
            site="xiaohongshu",
            workflow="prepare_publish_post",
            params={"title": "标题"},
            timeout_seconds=90,
        )
    )

    assert requests[0]["url"] == "http://127.0.0.1:18789/workflow/run"
    assert requests[0]["json"] == {
        "site": "xiaohongshu",
        "params": {"title": "标题"},
        "timeoutSeconds": 90,
        "workflow": "prepare_publish_post",
    }


def test_read_site_and_perform_action_use_kind_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[dict[str, object]] = []

    def return_success(method: str, url: str, **kwargs: object) -> httpx.Response:
        requests.append({"method": method, "url": url, **kwargs})
        return httpx.Response(200, json={"ok": True}, request=httpx.Request(method, url))

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_success))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    asyncio.run(client.read_site(site="xiaohongshu", kind="read_post", params={"url": "https://example.com"}))
    asyncio.run(client.perform_action(site="x", kind="add_bookmark", params={"url": "https://x.com/p/1"}))

    assert requests[0]["json"] == {
        "site": "xiaohongshu",
        "params": {"url": "https://example.com"},
        "kind": "read_post",
    }
    assert requests[1]["json"] == {
        "site": "x",
        "params": {"url": "https://x.com/p/1"},
        "kind": "add_bookmark",
    }


def test_business_helpers_call_expected_workflows(monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[dict[str, object]] = []

    def return_success(method: str, url: str, **kwargs: object) -> httpx.Response:
        requests.append({"method": method, "url": url, **kwargs})
        return httpx.Response(200, json={"ok": True}, request=httpx.Request(method, url))

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_success))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    asyncio.run(client.prepare_publish("xiaohongshu", {"title": "标题"}))
    asyncio.run(client.search("bilibili", "AI 自媒体"))
    asyncio.run(client.read_post_metrics("xiaohongshu", "https://example.com/post"))
    asyncio.run(client.read_profile_metrics("xiaohongshu", "https://example.com/profile"))

    assert requests[0]["json"] == {
        "site": "xiaohongshu",
        "params": {"title": "标题"},
        "workflow": "prepare_publish_post",
    }
    assert requests[1]["json"] == {
        "site": "bilibili",
        "params": {"keyword": "AI 自媒体", "query": "AI 自媒体"},
        "workflow": "search",
    }
    assert requests[2]["json"] == {
        "site": "xiaohongshu",
        "params": {"url": "https://example.com/post"},
        "workflow": "read_post_metrics",
    }
    assert requests[3]["json"] == {
        "site": "xiaohongshu",
        "params": {"url": "https://example.com/profile"},
        "workflow": "read_profile_metrics",
    }


def test_read_post_metrics_falls_back_to_read_post_when_capability_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[dict[str, object]] = []

    def return_response(method: str, url: str, **kwargs: object) -> httpx.Response:
        requests.append({"method": method, "url": url, **kwargs})
        body = kwargs.get("json")
        if isinstance(body, dict) and body.get("workflow") == "read_post_metrics":
            return httpx.Response(
                200,
                json={"ok": False, "error": {"code": "capability_missing", "message": "missing"}},
                request=httpx.Request(method, url),
            )
        return httpx.Response(200, json={"ok": True, "content": {"metrics": {"likes": 1}}}, request=httpx.Request(method, url))

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_response))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    data = asyncio.run(client.read_post_metrics("bilibili", "https://www.bilibili.com/video/BV1"))

    assert data["ok"] is True
    assert requests[0]["json"] == {
        "site": "bilibili",
        "params": {"url": "https://www.bilibili.com/video/BV1"},
        "workflow": "read_post_metrics",
    }
    assert requests[1]["json"] == {
        "site": "bilibili",
        "params": {"url": "https://www.bilibili.com/video/BV1"},
        "workflow": "read_post",
    }


def test_timeout_errors_are_converted(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_timeout(method: str, url: str, **kwargs: object) -> httpx.Response:
        raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(raise_timeout))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    with pytest.raises(BrowserBridgeTimeout):
        asyncio.run(client.health())


def test_connection_errors_are_converted(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_connect_error(method: str, url: str, **kwargs: object) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(raise_connect_error))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    with pytest.raises(BrowserBridgeUnavailable):
        asyncio.run(client.health())


def test_http_errors_are_converted(monkeypatch: pytest.MonkeyPatch) -> None:
    def return_server_error(method: str, url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(500, request=httpx.Request(method, url))

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_server_error))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    with pytest.raises(BrowserBridgeWorkflowError):
        asyncio.run(client.health())


def test_bridge_error_payload_is_converted(monkeypatch: pytest.MonkeyPatch) -> None:
    def return_bridge_error(method: str, url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(
            200,
            json={"ok": False, "error": {"code": "workflow_failed", "message": "failed"}},
            request=httpx.Request(method, url),
        )

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_bridge_error))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    with pytest.raises(BrowserBridgeWorkflowError):
        asyncio.run(client.health())


def test_capability_missing_error_is_converted(monkeypatch: pytest.MonkeyPatch) -> None:
    def return_capability_missing(method: str, url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "ok": False,
                "error": {
                    "code": "capability_missing",
                    "message": "workflow not supported",
                    "detail": {"workflow": "missing"},
                },
            },
            request=httpx.Request(method, url),
        )

    monkeypatch.setattr(browser_bridge_client.httpx, "AsyncClient", fake_async_client(return_capability_missing))

    client = BrowserBridgeClient("http://127.0.0.1:18789")
    with pytest.raises(BrowserBridgeCapabilityMissing):
        asyncio.run(client.run_workflow("xiaohongshu", "missing"))


def fake_async_client(handler):
    class FakeAsyncClient:
        def __init__(self, timeout: int) -> None:
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback) -> bool:
            return False

        async def request(self, method: str, url: str, **kwargs: object) -> httpx.Response:
            return handler(method, url, **kwargs)

    return FakeAsyncClient
