from __future__ import annotations

from dataclasses import dataclass, field

from .agent import plan_interests
from .models import Candidate, InterestPlan
from .ranking import rank
from .retrievers import search_hacker_news, search_youtube


@dataclass
class PipelineResult:
    plan: InterestPlan
    recommendations: list[Candidate]
    source_counts: dict[str, int]
    retry_used: bool = False
    youtube_demo: bool = False
    warnings: list[str] = field(default_factory=list)
    source_modes: dict[str, str] = field(default_factory=dict)
    retry_sources: tuple[str, ...] = ()
    retrieved_count: int = 0


class DiscoveryPipeline:
    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm

    def discover(self, reading: str, learning_goal: str = "") -> PipelineResult:
        if len(reading.strip()) < 80:
            raise ValueError("Paste at least 80 characters so the agent has enough context.")
        plan = plan_interests(reading, self.use_llm, learning_goal)
        return self.discover_from_plan(reading, plan)

    def discover_from_plan(self, reading: str, plan: InterestPlan) -> PipelineResult:
        """Run the shared retrieval budget and ranking for an explicit eval plan."""
        if len(reading.strip()) < 80:
            raise ValueError("Paste at least 80 characters so the agent has enough context.")
        warnings: list[str] = []
        retry_used = False
        retry_sources: list[str] = []
        source_modes = {"Hacker News": "live", "YouTube": "live"}
        try:
            hn = search_hacker_news(plan.hacker_news_query)
        except Exception as exc:
            hn = []
            source_modes["Hacker News"] = "unavailable"
            warnings.append(f"Hacker News retrieval failed: {type(exc).__name__}")
        try:
            youtube, demo = search_youtube(plan.youtube_query)
        except Exception as exc:
            youtube, demo = [], False
            source_modes["YouTube"] = "unavailable"
            warnings.append(f"YouTube retrieval failed: {type(exc).__name__}")

        # A source can technically succeed yet return too little variety for a
        # credible Top-5. Use the single allowed retry when either required
        # source yields fewer than five candidates.
        if len(hn) < 5 or len(youtube) < 5:
            retry_used = True
            anchor = plan.anchor_terms[0] if plan.anchor_terms else ""
            broader_query = " ".join(f"{anchor} {plan.topics[0]}".split()[:4])
            if len(hn) < 5:
                retry_sources.append("Hacker News")
                try:
                    hn = search_hacker_news(broader_query)
                    source_modes["Hacker News"] = "live"
                except Exception as exc:
                    source_modes["Hacker News"] = "unavailable"
                    warnings.append(f"Hacker News retry failed: {type(exc).__name__}")
            if len(youtube) < 5:
                retry_sources.append("YouTube")
                try:
                    youtube, demo = search_youtube(broader_query)
                    source_modes["YouTube"] = "demo" if demo else "live"
                except Exception as exc:
                    source_modes["YouTube"] = "unavailable"
                    warnings.append(f"YouTube retry failed: {type(exc).__name__}")

        recommendations = rank(hn + youtube, plan, 5)
        counts = {"Hacker News": len(hn), "YouTube": len(youtube)}
        if demo:
            source_modes["YouTube"] = "demo"
            warnings.append("YouTube is using the deterministic demo catalog. Add YOUTUBE_API_KEY for live results.")
        if plan.planning_method == "keyword":
            warnings.append("Keyword planning was used because the LLM was disabled or unavailable.")
        return PipelineResult(
            plan=plan,
            recommendations=recommendations,
            source_counts=counts,
            retry_used=retry_used,
            youtube_demo=demo,
            warnings=warnings,
            source_modes=source_modes,
            retry_sources=tuple(retry_sources),
            retrieved_count=len(hn) + len(youtube),
        )

