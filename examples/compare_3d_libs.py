"""
Example: Compare 3D rendering libraries on GitHub.
"""

import asyncio

from war.agents.researcher import ResearchAgent, ResearchConfig
from war.browser.controller import BrowserConfig


async def main():
    browser_config = BrowserConfig(headless=True)
    research_config = ResearchConfig(
        max_results=15,
        min_quality_score=3.0,
        sites=["github", "google"],
        include_comparison=True,  # Enable comparison table!
        deep_analysis=True,
    )

    async with ResearchAgent(
        browser_config=browser_config,
        research_config=research_config,
    ) as agent:
        report = await agent.research(
            "GitHub 上最近最火的 3D 渲染库，比较在 macOS 上的安装难度"
        )
        markdown = agent.format_report(report)
        print(markdown)


if __name__ == "__main__":
    asyncio.run(main())
