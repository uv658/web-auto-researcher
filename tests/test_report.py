"""
Tests for the Report Generator.
"""

from war.report.generator import ReportGenerator, ResearchItem


def test_generate_report():
    gen = ReportGenerator()
    items = [
        ResearchItem(
            title="Minimalist UI Design Guide",
            url="https://example.com/guide",
            source="Google",
            tags=["UI", "minimalist"],
            visual_insight="Clean layout with generous whitespace",
            quality_score=8.5,
        ),
        ResearchItem(
            title="Glassmorphism in 2026",
            url="https://example.com/glass",
            source="GitHub",
            tags=["glassmorphism", "trend"],
            visual_insight="Frosted glass effects with blur backdrop",
            quality_score=7.2,
        ),
    ]

    report = gen.generate(
        query="minimalist UI trends",
        items=items,
        keywords_used=["minimalist UI", "design trends 2026"],
    )

    assert report.query == "minimalist UI trends"
    assert len(report.items) == 2
    assert report.items[0].quality_score >= report.items[1].quality_score
    assert report.generated_at


def test_markdown_output():
    gen = ReportGenerator()
    items = [
        ResearchItem(
            title="Test Item",
            url="https://example.com",
            source="Google",
            tags=["test"],
            visual_insight="Test insight",
            quality_score=7.0,
        ),
    ]

    report = gen.generate(
        query="test query",
        items=items,
        keywords_used=["test"],
    )

    md = gen.to_markdown(report)
    assert "Web-Auto Research Report" in md
    assert "Test Item" in md
    assert "⭐ 7.0/10" in md


def test_comparison_table():
    gen = ReportGenerator(include_comparison=True)
    items = [
        ResearchItem(
            title="Item A",
            url="https://a.com",
            source="Google",
            tags=["UI"],
            visual_insight="Nice design",
            quality_score=8.0,
        ),
        ResearchItem(
            title="Item B",
            url="https://b.com",
            source="GitHub",
            tags=["UX"],
            visual_insight="Great UX",
            quality_score=7.5,
        ),
    ]

    report = gen.generate(query="compare", items=items, keywords_used=["compare"])
    assert report.comparison_table is not None
    assert "Item A" in report.comparison_table
    assert "Item B" in report.comparison_table
