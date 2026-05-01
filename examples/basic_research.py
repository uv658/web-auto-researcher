"""
Example: Research minimalist UI trends across multiple sites.
"""

import asyncio

from war.agents.researcher import ResearchAgent, ResearchConfig
from war.browser.controller import BrowserConfig


async def main():
    # Configure browser (visible mode for demo)
    browser_config = BrowserConfig(
        headless=True,
        browser_type="chromium",
        slow_mo=100,
    )

    # Configure research
    research_config = ResearchConfig(
        max_results=10,
        min_quality_score=4.0,
        sites=["google"],
        include_comparison=False,
        deep_analysis=True,
    )

    # Run research
    async with ResearchAgent(
        browser_config=browser_config,
        research_config=research_config,
    ) as agent:
        report = await agent.research("minimalist UI design trends 2026")
        markdown = agent.format_report(report)
        print(markdown)


if __name__ == "__main__":
    asyncio.run(main())
