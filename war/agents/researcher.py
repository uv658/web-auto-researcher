"""
Research Agent — The core orchestrator of Web-Auto Researcher.

Coordinates the full research pipeline:
  1. Keyword expansion from user query
  2. Browser navigation and human-like browsing
  3. Content filtering and quality scoring
  4. Visual analysis
  5. Report generation
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any

from war.browser.controller import BrowserConfig, BrowserController
from war.report.generator import ReportGenerator, ResearchItem
from war.vision.analyzer import VisionAnalyzer

logger = logging.getLogger(__name__)


# ── Site Presets ─────────────────────────────────────────────

SITE_PRESETS: dict[str, dict[str, str]] = {
    "google": {
        "search_url": "https://www.google.com/search?q={query}",
        "search_input": 'input[name="q"]',
        "result_selector": "div.g a",
    },
    "github": {
        "search_url": "https://github.com/search?q={query}&type=repositories",
        "search_input": 'input[name="query"]',
        "result_selector": 'a[href^="/"][class*="Link"]',
    },
    "bing": {
        "search_url": "https://www.bing.com/search?q={query}",
        "search_input": 'input[name="q"]',
        "result_selector": "li.b_algo h2 a",
    },
    "duckduckgo": {
        "search_url": "https://duckduckgo.com/?q={query}",
        "search_input": 'input[name="q"]',
        "result_selector": 'article a[data-testid="result-title-a"]',
    },
}

DEFAULT_SITE = "google"


# ── Config ───────────────────────────────────────────────────


@dataclass
class ResearchConfig:
    """Configuration for a research session."""

    max_results: int = 10
    min_quality_score: float = 3.0
    keywords_count: int = 5  # number of expanded keywords
    sites: list[str] = field(default_factory=lambda: ["google"])
    include_comparison: bool = False
    deep_analysis: bool = True  # visit each result page
    max_depth: int = 2  # how many pages deep to follow links
    screenshot_analysis: bool = True
    language: str = "auto"  # auto-detect, zh, en


# ── Agent ────────────────────────────────────────────────────


class ResearchAgent:
    """
    The Web-Auto Researcher agent.

    Usage:
        async with ResearchAgent() as agent:
            report = await agent.research("minimalist UI trends 2026")
            print(agent.format_report(report))
    """

    def __init__(
        self,
        browser_config: BrowserConfig | None = None,
        research_config: ResearchConfig | None = None,
    ) -> None:
        self.browser_config = browser_config or BrowserConfig()
        self.research_config = research_config or ResearchConfig()
        self.browser = BrowserController(self.browser_config)
        self.vision = VisionAnalyzer()
        self.report_gen = ReportGenerator(
            include_comparison=self.research_config.include_comparison
        )

    async def __aenter__(self) -> "ResearchAgent":
        await self.browser.start()
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.browser.stop()

    # ── Main Research Pipeline ───────────────────────────────

    async def research(self, query: str) -> dict[str, Any]:
        """
        Execute a full research pipeline.

        Args:
            query: User's research query (can be vague).

        Returns:
            A ResearchReport serialized as dict.
        """
        logger.info("Starting research: %s", query)

        # Step 1: Expand keywords
        keywords = self._expand_keywords(query)
        logger.info("Expanded keywords: %s", keywords)

        # Step 2: Search and collect results
        all_items: list[ResearchItem] = []

        for site in self.research_config.sites:
            for keyword in keywords:
                if len(all_items) >= self.research_config.max_results:
                    break
                items = await self._search_and_collect(keyword, site)
                all_items.extend(items)

        # Step 3: Deduplicate
        seen_urls: set[str] = set()
        unique_items: list[ResearchItem] = []
        for item in all_items:
            if item.url not in seen_urls:
                seen_urls.add(item.url)
                unique_items.append(item)

        # Step 4: Filter low quality
        filtered = [
            item for item in unique_items
            if item.quality_score >= self.research_config.min_quality_score
        ]

        # Step 5: Generate report
        report = self.report_gen.generate(
            query=query,
            items=filtered[: self.research_config.max_results],
            keywords_used=keywords,
        )

        logger.info(
            "Research complete: %d items collected, %d after filtering",
            len(all_items),
            len(filtered),
        )

        return self._report_to_dict(report)

    def format_report(self, report_dict: dict[str, Any]) -> str:
        """Format a report dict as Markdown."""
        from war.report.generator import ResearchItem

        items = []
        for i in report_dict.get("items", []):
            items.append(ResearchItem(
                title=i["title"],
                url=i["url"],
                source=i["source"],
                tags=i["tags"],
                visual_insight=i["visual_insight"],
                quality_score=i["quality_score"],
            ))

        report = ReportGenerator(
            include_comparison=report_dict.get("comparison_table") is not None
        ).generate(
            query=report_dict["query"],
            items=items,
            keywords_used=report_dict.get("keywords_used", []),
            summary=report_dict.get("summary", ""),
        )

        return self.report_gen.to_markdown(report)

    # ── Keyword Expansion ────────────────────────────────────

    def _expand_keywords(self, query: str) -> list[str]:
        """
        Expand a user query into 3-5 search-friendly keywords.

        Simple heuristic-based expansion. In production, this would
        call an LLM API for smarter keyword generation.
        """
        keywords = [query]

        # Add English translation hint if Chinese detected
        has_chinese = any("\u4e00" <= c <= "\u9fff" for c in query)
        if has_chinese:
            keywords.append(f"{query} design trends")
            keywords.append(f"{query} best practices")

        # Add year context
        from datetime import datetime
        year = datetime.now().year
        keywords.append(f"{query} {year}")

        # Add related terms
        keywords.append(f"{query} inspiration")

        return keywords[: self.research_config.keywords_count]

    # ── Search & Collect ─────────────────────────────────────

    async def _search_and_collect(
        self, keyword: str, site: str
    ) -> list[ResearchItem]:
        """Search for a keyword on a site and collect results."""
        preset = SITE_PRESETS.get(site, SITE_PRESETS[DEFAULT_SITE])
        items: list[ResearchItem] = []

        try:
            # Navigate to search
            url = preset["search_url"].format(query=keyword)
            await self.browser.goto(url)

            # Dismiss popups
            await self.browser.dismiss_popup()

            # Extract search results
            results = await self.browser.query_selector_all(preset["result_selector"])

            for result in results[:10]:
                title = result.get("text", "").strip()
                href = result.get("href", "").strip()

                if not title or not href:
                    continue

                # Resolve relative URLs
                if href.startswith("/"):
                    base = preset["search_url"].split("/search")[0]
                    href = base + href

                # Score the result
                score = self._score_result(title, href)

                if self.research_config.deep_analysis and href.startswith("http"):
                    # Visit the page for deeper analysis
                    insight = await self._deep_analyze(href)
                else:
                    insight = f"Search result for '{keyword}'"

                items.append(ResearchItem(
                    title=title[:200],
                    url=href,
                    source=site.title(),
                    tags=self._extract_tags(title),
                    visual_insight=insight,
                    quality_score=score,
                ))

                if len(items) >= self.research_config.max_results:
                    break

        except Exception as e:
            logger.warning("Search failed for '%s' on %s: %s", keyword, site, e)

        return items

    async def _deep_analyze(self, url: str) -> str:
        """Visit a URL and perform deep visual analysis."""
        try:
            await self.browser.goto(url, wait_until="domcontentloaded")
            await self.browser.dismiss_popup()

            analysis = await self.vision.analyze_page(self.browser.page)
            return analysis.insight

        except Exception as e:
            logger.warning("Deep analysis failed for %s: %s", url, e)
            return "Analysis unavailable"

    # ── Scoring ──────────────────────────────────────────────

    def _score_result(self, title: str, url: str) -> float:
        """
        Score a search result based on heuristics.

        In production, this would use ML/AI for smarter scoring.
        """
        score = 5.0

        # Boost known high-quality sources
        quality_domains = [
            "github.com", "dribbble.com", "behance.net",
            "medium.com", "dev.to", "xiaohongshu.com",
            "instagram.com", "pinterest.com", "awwwards.com",
        ]
        for domain in quality_domains:
            if domain in url:
                score += 1.5
                break

        # Boost longer, descriptive titles
        if 20 < len(title) < 100:
            score += 0.5

        # Penalize very short titles (likely ads)
        if len(title) < 10:
            score -= 1.0

        # Penalize obvious ads
        ad_keywords = ["广告", "sponsored", "ad", "推广", "营销号"]
        for kw in ad_keywords:
            if kw in title.lower():
                score -= 2.0
                break

        return round(min(max(score, 1.0), 10.0), 1)

    def _extract_tags(self, title: str) -> list[str]:
        """Extract trend tags from a title."""
        tags = []
        keywords = [
            "UI", "UX", "design", "minimalist", "3D", "glassmorphism",
            "AI", "trend", "trending", "best", "top", "popular",
            "极简", "设计", "趋势", "流行", "风格", "3D渲染",
        ]
        title_lower = title.lower()
        for kw in keywords:
            if kw.lower() in title_lower:
                tags.append(kw)
        return tags[:5] or ["general"]

    # ── Serialization ────────────────────────────────────────

    def _report_to_dict(self, report: Any) -> dict[str, Any]:
        """Convert a ResearchReport to a JSON-serializable dict."""
        return {
            "query": report.query,
            "summary": report.summary,
            "generated_at": report.generated_at,
            "keywords_used": report.keywords_used,
            "items": [
                {
                    "title": item.title,
                    "url": item.url,
                    "source": item.source,
                    "tags": item.tags,
                    "visual_insight": item.visual_insight,
                    "quality_score": item.quality_score,
                }
                for item in report.items
            ],
            "comparison_table": report.comparison_table,
        }
