from typing import Any

import httpx

from packages.integrations.browser_bridge.errors import (
    BrowserBridgeCapabilityMissing,
    BrowserBridgeTimeout,
    BrowserBridgeUnavailable,
    BrowserBridgeWorkflowError,
)


class BrowserBridgeClient:
    """HTTP client for external browser-bridge.

    This is the only allowed access layer for browser-bridge.
    """

    def __init__(self, base_url: str, timeout_seconds: int = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._client = httpx.AsyncClient(timeout=timeout_seconds)

    async def close(self) -> None:
        await self._client.aclose()

    async def health(self) -> dict[str, Any]:
        return await self._request("GET", "/health")

    async def get_capabilities(self, site: str) -> dict[str, Any]:
        return await self._request("GET", f"/site/capabilities?site={site}")

    async def run_workflow(
        self,
        site: str,
        workflow: str,
        params: dict[str, Any] | None = None,
        timeout_seconds: int | None = None,
        target_id: str | None = None,
    ) -> dict[str, Any]:
        body = self._bridge_body(site=site, params=params, timeout_seconds=timeout_seconds, target_id=target_id)
        body["workflow"] = workflow
        return await self._request("POST", "/workflow/run", json=body)

    async def read_site(
        self,
        site: str,
        kind: str,
        params: dict[str, Any] | None = None,
        timeout_seconds: int | None = None,
        target_id: str | None = None,
    ) -> dict[str, Any]:
        body = self._bridge_body(site=site, params=params, timeout_seconds=timeout_seconds, target_id=target_id)
        body["kind"] = kind
        return await self._request("POST", "/site/read", json=body)

    async def perform_action(
        self,
        site: str,
        kind: str,
        params: dict[str, Any] | None = None,
        timeout_seconds: int | None = None,
        target_id: str | None = None,
    ) -> dict[str, Any]:
        body = self._bridge_body(site=site, params=params, timeout_seconds=timeout_seconds, target_id=target_id)
        body["kind"] = kind
        return await self._request("POST", "/site/action", json=body)

    async def read_post(
        self,
        platform: str,
        post_url: str,
        timeout_seconds: int | None = None,
    ) -> dict[str, Any]:
        return await self.run_workflow(
            site=platform,
            workflow="read_post",
            params={"url": post_url},
            timeout_seconds=timeout_seconds,
        )

    async def search(
        self,
        platform: str,
        query: str,
        timeout_seconds: int | None = None,
    ) -> dict[str, Any]:
        return await self.run_workflow(
            site=platform,
            workflow="search",
            params={"keyword": query, "query": query},
            timeout_seconds=timeout_seconds,
        )

    async def prepare_publish(self, platform: str, params: dict[str, Any]) -> dict[str, Any]:
        """Prepare a publish page through browser-bridge workflow.

        The final publish click should remain human-confirmed by default.
        """
        return await self.run_workflow(site=platform, workflow="prepare_publish_post", params=params)

    async def read_post_metrics(self, platform: str, post_url: str) -> dict[str, Any]:
        try:
            return await self.run_workflow(site=platform, workflow="read_post_metrics", params={"url": post_url})
        except BrowserBridgeCapabilityMissing:
            return await self.read_post(platform, post_url)

    async def read_profile_metrics(self, platform: str, profile_url: str) -> dict[str, Any]:
        return await self.run_workflow(site=platform, workflow="read_profile_metrics", params={"url": profile_url})

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = await self._client.request(method, url, **kwargs)
            response.raise_for_status()
            data = response.json()
        except httpx.TimeoutException as exc:
            raise BrowserBridgeTimeout(f"browser-bridge timeout: {url}") from exc
        except httpx.ConnectError as exc:
            raise BrowserBridgeUnavailable(f"browser-bridge unavailable: {url}") from exc
        except httpx.HTTPStatusError as exc:
            raise BrowserBridgeWorkflowError(f"browser-bridge HTTP error {exc.response.status_code}: {url}") from exc

        if isinstance(data, dict) and data.get("ok") is False:
            error = data.get("error")
            if isinstance(error, dict) and error.get("code") == "capability_missing":
                raise BrowserBridgeCapabilityMissing(str(data))
            raise BrowserBridgeWorkflowError(str(data))
        return data

    def _bridge_body(
        self,
        site: str,
        params: dict[str, Any] | None,
        timeout_seconds: int | None,
        target_id: str | None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"site": site, "params": params or {}}
        if timeout_seconds is not None:
            body["timeoutSeconds"] = timeout_seconds
        if target_id is not None:
            body["targetId"] = target_id
        return body
