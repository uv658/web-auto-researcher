# 🔍 Web-Auto Researcher (WAR)

> An AI-powered web research agent with **visual perception** and **dynamic interaction** capabilities.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Playwright](https://img.shields.io/badge/Browser-Playwright-green.svg)](https://playwright.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](Dockerfile)

---

## 🌟 What is WAR?

Web-Auto Researcher is **not just a web scraper**. It's an intelligent research agent that simulates **human browsing behavior** to extract high-quality, structured data from complex modern websites.

### Three-Layer Architecture

```
┌─────────────────────────────────────────────┐
│              👁️ Perception Layer             │
│   DOM parsing + visual analysis to          │
│   understand buttons, inputs, and popups    │
├─────────────────────────────────────────────┤
│              🧠 Decision Layer               │
│   "This page isn't what I want → go back"   │
│   "This comment is valuable → expand more"  │
├─────────────────────────────────────────────┤
│              🤖 Execution Layer              │
│   Click, scroll, type, and bypass           │
│   anti-bot verification                     │
└─────────────────────────────────────────────┘
```

### Key Features

- 🎯 **Smart Keyword Expansion** — Turn vague queries into precise search terms
- 🖱️ **Human-like Browsing** — Realistic click, scroll, and type with natural delays
- 🛡️ **Anti-Detection** — Stealth mode, popup dismissal, login-wall bypass
- 🎨 **Visual Analysis** — Extract color palettes, layout styles, typography patterns
- 📊 **Quality Scoring** — Auto-rate content on a 1-10 scale, filter low-quality results
- 📝 **Structured Reports** — Markdown tables with tags, insights, scores, and links
- 📈 **Comparison Tables** — Side-by-side comparison when researching alternatives
- 🐳 **Docker Ready** — Run in a containerized headless Chromium environment

---

## 🚀 Quick Start

### Installation

```bash
# Clone the repo
git clone https://github.com/uv658/web-auto-researcher.git
cd web-auto-researcher

# Quick setup (creates venv + installs deps + Playwright)
bash scripts/setup.sh

# Or manual install
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
playwright install chromium
```

### Docker

```bash
# Build and run
docker-compose up

# Run a research task
docker-compose run war research "minimalist UI trends 2026" --sites google,github
```

### Usage

```bash
# Basic research
war research "minimalist UI design trends"

# Research with comparison
war research "GitHub 上最近最火的 3D 渲染库" --sites google,github --compare

# Control output
war research "glassmorphism inspiration" --max 5 --min-score 7.0 --output report.md

# JSON output
war research "neo-brutalist web design" --format json --output results.json

# Expand keywords without running
war keywords "极简风格设计"

# Visible browser mode (for debugging)
war research "design inspiration" --visible
```

### Python API

```python
import asyncio
from war.agents.researcher import ResearchAgent, ResearchConfig
from war.browser.controller import BrowserConfig

async def main():
    config = ResearchConfig(
        max_results=10,
        sites=["google", "github"],
        include_comparison=True,
        deep_analysis=True,
    )

    async with ResearchAgent(research_config=config) as agent:
        report = await agent.research("minimalist UI trends 2026")
        print(agent.format_report(report))

asyncio.run(main())
```

---

## 🏗️ Architecture

```
web-auto-researcher/
├── war/                        # Core package
│   ├── agents/
│   │   └── researcher.py       # Main research orchestrator
│   ├── browser/
│   │   └── controller.py       # Playwright browser automation
│   ├── vision/
│   │   └── analyzer.py         # Visual perception & color analysis
│   ├── report/
│   │   └── generator.py        # Markdown report generation
│   ├── prompts/
│   │   └── system_prompt.py    # WAR agent system prompt
│   └── cli.py                  # CLI entry point
├── config/
│   └── default.ini             # Default configuration
├── examples/
│   ├── basic_research.py       # Simple research example
│   └── compare_3d_libs.py      # Comparison research example
├── tests/                      # Test suite
├── scripts/
│   └── setup.sh                # Quick setup script
├── Dockerfile                  # Docker container
├── docker-compose.yml
├── pyproject.toml              # Python package config
└── README.md
```

---

## 📋 Output Format

WAR generates professional Markdown tables:

```markdown
# 🔍 Web-Auto Research Report

**Query:** minimalist UI trends 2026
**Keywords:** minimalist UI trends 2026, minimalist UI design trends, ...

## 📊 Results

| # | Title | Tags | Visual Insight | Score | Link |
|---|-------|------|----------------|-------|------|
| 1 | Minimalist Design Guide | UI, minimalist | Clean layout with... | ⭐ 8.5/10 | [🔗 Link](...) |
| 2 | ... | ... | ... | ... | ... |

## 📈 Comparison Table (if --compare)

| Feature | Project A | Project B |
|---------|-----------|-----------|
| Score   | ⭐ 8.5/10 | ⭐ 7.2/10 |
| ...     | ...       | ...       |
```

---

## 🧠 The WAR System Prompt

WAR's intelligence comes from its carefully designed system prompt. You can use it standalone in platforms like **Dify**, **Coze**, or **OpenClaw**:

<details>
<summary>📄 View Full System Prompt</summary>

```
[Role]
你是一位拥有高级审美和严谨逻辑的 Web-Auto Researcher (WAR)。
你专注于在复杂的现代网页（如小红书、Instagram、GitHub、Behance）中自动穿梭，
提取极具商业价值的视觉趋势和结构化数据。

[Goal]
接收用户的一个模糊指令（如"找一下最近流行的极简风格 UI"），自动拆解为搜索关键词，
进入目标网站，筛选高赞/高质量内容，并生成一份包含图片链接、核心卖点和趋势分析的报告。

[Action Logic]
1. 关键词发散：根据用户需求，扩展出 3-5 个中英文关键词。
2. 模拟人类操作：优先点击高赞内容，处理弹窗，触发懒加载。
3. 视觉评价标准：识别主色调、排版风格，进行专业标注。
4. 去伪存真：过滤广告、营销号和低质量重复内容。

[Output Format]
Markdown 表格：Title | Tags | Visual Insight | Score | Link

[Constraint]
- 严禁返回 404 或死链
- 适配 macOS 浏览器环境（Chromium/Playwright）
- 涉及对比时增加"总结性对比表"
```

See [`war/prompts/system_prompt.py`](war/prompts/system_prompt.py) for the complete prompt.
</details>

---

## 🔧 Tech Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Framework** | Playwright | Browser automation with human-like behavior |
| **Vision** | DOM CSS analysis | Color extraction, layout classification |
| **Environment** | Docker + Chromium | Isolated headless browser |
| **Language** | Python 3.10+ | Async-first architecture |
| **Output** | Markdown / JSON | Structured report generation |

---

## 🎯 Use Cases

| Scenario | Example Query |
|----------|--------------|
| **Design Trends** | "Find trending minimalist UI designs" |
| **Tech Comparison** | "Compare popular 3D rendering libraries on GitHub" |
| **Market Research** | "What are the top AI startups in 2026?" |
| **Content Curation** | "Best Behance portfolios for glassmorphism" |
| **Competitive Analysis** | "Compare top 5 landing page designs of SaaS tools" |

---

## ⚙️ Configuration

Edit `config/default.ini` or use CLI flags:

| Flag | Config Key | Default | Description |
|------|-----------|---------|-------------|
| `--sites` | `sites` | `google` | Target sites (comma-separated) |
| `--max` | `max_results` | `10` | Max results per research |
| `--min-score` | `min_quality_score` | `3.0` | Min quality score (1-10) |
| `--compare` | `include_comparison` | `false` | Include comparison table |
| `--no-deep` | `deep_analysis` | `true` | Skip deep page visits |
| `--visible` | `headless` | `true` | Show browser window |

---

## 🧪 Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint
ruff check war/ tests/

# Type check
mypy war/
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

---

## 🙏 Acknowledgments

- [Playwright](https://playwright.dev/) — Browser automation framework
- [Browser Use](https://github.com/browser-use/browser-use) — Inspiration for LLM-driven browser control
- [OpenClaw](https://github.com/openclaw/openclaw) — Agent framework reference

---

<p align="center">
  Built with 🔍 by <a href="https://github.com/uv658">uv658</a>
</p>
