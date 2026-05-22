import json
import logging

import httpx

logger = logging.getLogger(__name__)

_FALLBACK_RESULT = json.dumps(
    {
        "trend": "insufficient_data",
        "trend_detail": "",
        "anomalies": [],
        "summary": "",
        "suggested_action": "",
    },
    ensure_ascii=False,
)


class ReviewAgent:
    """LLM 调用封装，为 T013/T014 Agent class 打样。"""

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.model = model

    async def analyze(self, system_prompt: str, user_message: str) -> str:
        """调 LLM 并返回原始文本。失败时返回降级 JSON 字符串，不抛异常。"""
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_message},
                        ],
                        "temperature": 0.3,
                        "max_tokens": 2000,
                    },
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except Exception:
            logger.exception("ReviewAgent LLM call failed")
            return _FALLBACK_RESULT
