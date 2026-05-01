#!/usr/bin/env python3
"""
Web-Auto Researcher (WAR) — CLI Entry Point.

Usage:
    war research "minimalist UI trends"
    war research "GitHub 上最火的 3D 渲染库" --sites google,github --max 10
    war keywords "极简风格设计"
    war version
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from war import __version__


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="war",
        description="Web-Auto Researcher — AI-powered web research agent",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # ── research command ──
    research_parser = subparsers.add_parser(
        "research",
        help="Execute a full research pipeline",
    )
    research_parser.add_argument(
        "query",
        type=str,
        help="Research query (can be vague)",
    )
    research_parser.add_argument(
        "--sites",
        type=str,
        default="google",
        help="Target sites, comma-separated (default: google)",
    )
    research_parser.add_argument(
        "--max",
        type=int,
        default=10,
        help="Maximum number of results (default: 10)",
    )
    research_parser.add_argument(
        "--min-score",
        type=float,
        default=3.0,
        help="Minimum quality score 1-10 (default: 3.0)",
    )
    research_parser.add_argument(
        "--compare",
        action="store_true",
        help="Include comparison table in report",
    )
    research_parser.add_argument(
        "--no-deep",
        action="store_true",
        help="Skip deep page analysis (faster)",
    )
    research_parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output file path (default: stdout)",
    )
    research_parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    research_parser.add_argument(
        "--visible",
        action="store_true",
        help="Run browser in visible (non-headless) mode",
    )

    # ── keywords command ──
    kw_parser = subparsers.add_parser(
        "keywords",
        help="Expand a query into search keywords",
    )
    kw_parser.add_argument(
        "query",
        type=str,
        help="Query to expand",
    )

    # ── version command ──
    subparsers.add_parser("version", help="Show version")

    return parser


async def run_research(args: argparse.Namespace) -> None:
    """Execute the research pipeline."""
    from war.agents.researcher import ResearchAgent, ResearchConfig
    from war.browser.controller import BrowserConfig

    browser_config = BrowserConfig(
        headless=not args.visible,
    )

    research_config = ResearchConfig(
        max_results=args.max,
        min_quality_score=args.min_score,
        sites=[s.strip() for s in args.sites.split(",")],
        include_comparison=args.compare,
        deep_analysis=not args.no_deep,
    )

    async with ResearchAgent(
        browser_config=browser_config,
        research_config=research_config,
    ) as agent:
        report_dict = await agent.research(args.query)

    if args.format == "json":
        output = json.dumps(report_dict, ensure_ascii=False, indent=2)
    else:
        output = agent.format_report(report_dict)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"✅ Report saved to: {args.output}")
    else:
        print(output)


def run_keywords(args: argparse.Namespace) -> None:
    """Expand keywords without running research."""
    from war.agents.researcher import ResearchAgent

    agent = ResearchAgent()
    keywords = agent._expand_keywords(args.query)

    print(f"📌 Expanded keywords for: \"{args.query}\"")
    for i, kw in enumerate(keywords, 1):
        print(f"  {i}. {kw}")


def main() -> None:
    parser = create_parser()
    args = parser.parse_args()

    if args.command == "version":
        print(f"Web-Auto Researcher v{__version__}")
    elif args.command == "research":
        asyncio.run(run_research(args))
    elif args.command == "keywords":
        run_keywords(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
