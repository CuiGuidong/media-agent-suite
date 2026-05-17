import json
import logging
import re

import httpx

logger = logging.getLogger(__name__)

CATEGORIES = ["科技", "娱乐", "生活", "知识", "财经", "社会", "体育", "其他"]

SYSTEM_PROMPT = """你是一个自媒体内容分析师。请对以下热点内容进行分析。

对每个热点：
1. 分类：从 [科技, 娱乐, 生活, 知识, 财经, 社会, 体育, 其他] 中选择最匹配的类别
2. 评分：0-100 分，考虑热度、与自媒体运营的相关性、可操作性
3. 摘要：一句话中文摘要，突出为什么这个热点值得自媒体人关注

严格输出 JSON 数组，不要包含其他内容:
[{"category": "...", "score": 85, "summary": "..."}]"""

DEFAULT_RESULT = {"category": "其他", "score": 0, "summary": ""}


async def classify_and_score(
    items: list[dict],
    base_url: str,
    api_key: str,
    model: str,
) -> list[dict]:
    """Call LLM to classify, score, and summarize trending items.

    Each item dict should have 'title' and 'snippet' keys.
    Returns list of dicts with 'category', 'score', 'summary' keys.
    """
    if not items:
        return []

    user_parts = []
    for i, item in enumerate(items):
        title = item.get("title", "")
        snippet = item.get("snippet", "")
        user_parts.append(f"{i + 1}. 标题: {title}\n   摘要: {snippet}")
    user_msg = "\n\n".join(user_parts)

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_msg},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 4000,
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            results = _parse_json_results(content)
            if results and len(results) >= len(items):
                return results[: len(items)]
            if results:
                logger.warning(
                    "AI returned %d results for %d items", len(results), len(items)
                )
                return _pad_results(results, len(items))
            logger.warning("AI returned no parseable results, using defaults")
            return [DEFAULT_RESULT.copy() for _ in items]
    except Exception:
        logger.exception("AI processing failed")
        return [DEFAULT_RESULT.copy() for _ in items]


def _parse_json_results(content: str) -> list[dict] | None:
    """Extract JSON array from LLM response, handling markdown code blocks."""
    # Try direct parse first
    try:
        result = json.loads(content.strip())
        if isinstance(result, list):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    # Try extracting from markdown code block
    match = re.search(r"```(?:json)?\s*(\[[\s\S]*?\])\s*```", content)
    if match:
        try:
            result = json.loads(match.group(1))
            if isinstance(result, list):
                return result
        except (json.JSONDecodeError, ValueError):
            pass

    # Try finding any JSON array in the content
    match = re.search(r"\[[\s\S]*\]", content)
    if match:
        try:
            result = json.loads(match.group(0))
            if isinstance(result, list):
                return result
        except (json.JSONDecodeError, ValueError):
            pass

    return None


def _pad_results(results: list[dict], count: int) -> list[dict]:
    padded = list(results)
    while len(padded) < count:
        padded.append(DEFAULT_RESULT.copy())
    return padded[:count]
