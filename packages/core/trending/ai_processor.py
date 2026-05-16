import json
import logging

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
        async with httpx.AsyncClient(timeout=60) as client:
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
                    "max_tokens": 2000,
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            # Try to extract JSON from markdown code blocks
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            results = json.loads(content.strip())
            if isinstance(results, list) and len(results) == len(items):
                return results
            logger.warning("AI returned %d results for %d items", len(results), len(items))
            return _pad_results(results, len(items))
    except Exception:
        logger.exception("AI processing failed")
        return [{"category": "其他", "score": 0, "summary": ""} for _ in items]


def _pad_results(results: list[dict], count: int) -> list[dict]:
    default = {"category": "其他", "score": 0, "summary": ""}
    while len(results) < count:
        results.append(default)
    return results[:count]
