import json
import re
from datetime import datetime

from sqlalchemy.orm import Session

from packages.agents.review_agent import ReviewAgent
from packages.core.entities import MetricSnapshotRead, PublishedPostRead
from packages.storage.repositories import MetricsRepository

SYSTEM_PROMPT = """你是一个自媒体数据分析师。请根据以下作品的指标时间序列，给出分析结论。

输出严格 JSON 格式（不要包含其他内容）：
{
  "trend": "rising|declining|stable",
  "trend_detail": "一句话描述趋势",
  "anomalies": ["异常点1", "异常点2"],
  "summary": "一句话总结",
  "suggested_action": "简短运营建议"
}

分析要点：
1. 趋势：综合浏览量、互动量的整体走势
2. 异常：某天数据突变或与整体趋势相反的点
3. 总结：该作品的整体表现判断
4. 建议：基于数据给出可操作的下一步（如追投、观察、放弃、调整方向）"""

_INSUFFICIENT_DATA = {
    "trend": "insufficient_data",
    "trend_detail": "",
    "anomalies": [],
    "summary": "指标数据不足，需至少 2 条快照",
    "suggested_action": "",
}


class ReviewResult:
    def __init__(
        self,
        post_id: int,
        platform_code: str,
        title: str | None,
        snapshots_used: int,
        analysis: dict,
    ) -> None:
        self.post_id = post_id
        self.platform_code = platform_code
        self.title = title
        self.snapshots_used = snapshots_used
        self.analysis = analysis

    def to_dict(self) -> dict:
        return {
            "post_id": self.post_id,
            "platform_code": self.platform_code,
            "title": self.title,
            "snapshots_used": self.snapshots_used,
            "analysis": self.analysis,
        }


class ReviewService:
    def __init__(self, session: Session, agent: ReviewAgent) -> None:
        self.repository = MetricsRepository(session)
        self.agent = agent

    async def review_post(self, published_post_id: int) -> ReviewResult | None:
        """返回 ReviewResult，post 不存在时返回 None。"""
        post = self.repository.get_published_post(published_post_id)
        if post is None:
            return None

        snapshots = self.repository.list_snapshots(published_post_id)
        post_read = PublishedPostRead.model_validate(post)
        snapshot_reads = [MetricSnapshotRead.model_validate(s) for s in snapshots]

        if len(snapshot_reads) < 2:
            return ReviewResult(
                post_id=post_read.id,
                platform_code=post_read.platform_code,
                title=post_read.title,
                snapshots_used=len(snapshot_reads),
                analysis=_INSUFFICIENT_DATA,
            )

        user_message = self._build_user_message(post_read, snapshot_reads)
        raw_text = await self.agent.analyze(SYSTEM_PROMPT, user_message)
        analysis = self._parse_llm_response(raw_text)

        return ReviewResult(
            post_id=post_read.id,
            platform_code=post_read.platform_code,
            title=post_read.title,
            snapshots_used=len(snapshot_reads),
            analysis=analysis,
        )

    def _build_user_message(
        self, post: PublishedPostRead, snapshots: list[MetricSnapshotRead]
    ) -> str:
        lines = [
            f"平台：{post.platform_code}",
            f"标题：{post.title or '无标题'}",
            f"发布时间：{post.published_at or '未知'}",
            "",
            "指标时间序列：",
            "| 时间 | 浏览量 | 点赞 | 评论 | 转发 | 收藏 |",
            "|------|--------|------|------|------|------|",
        ]
        for s in snapshots:
            time_str = (
                s.collected_at.strftime("%m-%d %H:%M")
                if isinstance(s.collected_at, datetime)
                else str(s.collected_at)
            )
            lines.append(
                f"| {time_str} | {s.views or '-'} | {s.likes or '-'} | "
                f"{s.comments or '-'} | {s.shares or '-'} | {s.favorites or '-'} |"
            )
        return "\n".join(lines)

    def _parse_llm_response(self, raw_text: str) -> dict:
        try:
            result = json.loads(raw_text.strip())
            if isinstance(result, dict) and "trend" in result:
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        match = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", raw_text)
        if match:
            try:
                result = json.loads(match.group(1))
                if isinstance(result, dict) and "trend" in result:
                    return result
            except (json.JSONDecodeError, ValueError):
                pass

        return {
            "trend": "insufficient_data",
            "trend_detail": "",
            "anomalies": [],
            "summary": raw_text,
            "suggested_action": "",
        }
