"""
Vision Analyzer — Visual perception layer for web pages.

Analyzes screenshots and DOM to extract:
  - Color palette (dominant colors)
  - Layout style (minimalist, glassmorphism, brutalist, etc.)
  - Typography patterns
  - Visual quality scoring
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

# ── Data Classes ─────────────────────────────────────────────


@dataclass
class ColorInfo:
    """A detected color with its frequency."""

    hex_value: str
    rgb: tuple[int, int, int]
    frequency: float  # 0.0 ~ 1.0
    name: str = ""  # optional human-readable name


@dataclass
class VisualAnalysis:
    """Complete visual analysis of a web page."""

    dominant_colors: list[ColorInfo]
    layout_style: str  # e.g., "minimalist", "glassmorphism", "brutalist"
    typography_style: str  # e.g., "sans-serif-clean", "serif-editorial"
    visual_quality_score: float  # 0.0 ~ 10.0
    insight: str  # 100-char professional analysis
    tags: list[str]


# ── Style Definitions ────────────────────────────────────────

LAYOUT_STYLES: dict[str, list[str]] = {
    "minimalist": ["whitespace", "clean", "minimal", "simple", "zen"],
    "glassmorphism": ["blur", "glass", "frosted", "translucent", "backdrop-filter"],
    "brutalist": ["raw", "bold", "harsh", "monospace", "brutalist"],
    "neobrutalist": ["neo-brutalist", "thick-border", "shadow", "colorful", "neo"],
    "skeuomorphic": ["realistic", "texture", "shadow", "gradient", "skeuo"],
    "flat": ["flat", "material", "solid-color", "no-shadow"],
    "gradient-rich": ["gradient", "mesh-gradient", "aurora", "vibrant"],
}

TYPOGRAPHY_STYLES: dict[str, list[str]] = {
    "sans-serif-clean": ["inter", "helvetica", "roboto", "system-ui", "clean"],
    "serif-editorial": ["georgia", "times", "garamond", "playfair", "editorial"],
    "monospace-tech": ["mono", "consolas", "fira-code", "jetbrains", "code"],
    "display-bold": ["impact", "bold", "display", "headline", "statement"],
}

COLOR_NAMES: dict[str, str] = {
    "#FFFFFF": "White",
    "#000000": "Black",
    "#FF0000": "Red",
    "#00FF00": "Green",
    "#0000FF": "Blue",
    "#FF6B6B": "Coral",
    "#4ECDC4": "Teal",
    "#45B7D1": "Sky Blue",
    "#96CEB4": "Sage",
    "#FFEAA7": "Cream",
    "#DDA0DD": "Plum",
    "#98D8C8": "Mint",
    "#F7DC6F": "Gold",
    "#BB8FCE": "Lavender",
    "#85C1E9": "Light Blue",
}


class VisionAnalyzer:
    """
    Analyzes the visual characteristics of web pages using
    DOM inspection and (optionally) screenshot-based color analysis.
    """

    def __init__(self, use_screenshot: bool = True) -> None:
        self.use_screenshot = use_screenshot

    async def analyze_page(self, page: Any) -> VisualAnalysis:
        """
        Perform a complete visual analysis on a Playwright Page.
        Combines DOM-based style extraction with screenshot color analysis.
        """
        # Extract CSS/DOM style data
        dom_styles = await self._extract_dom_styles(page)

        # Analyze colors from DOM
        dominant_colors = await self._analyze_colors(page, dom_styles)

        # Determine layout style
        layout_style = self._classify_layout(dom_styles)

        # Determine typography
        typography_style = self._classify_typography(dom_styles)

        # Generate tags
        tags = self._generate_tags(layout_style, typography_style, dominant_colors)

        # Compute visual quality score
        quality_score = self._compute_quality_score(dom_styles, dominant_colors)

        # Generate insight text
        insight = self._generate_insight(layout_style, typography_style, dominant_colors, quality_score)

        return VisualAnalysis(
            dominant_colors=dominant_colors[:5],
            layout_style=layout_style,
            typography_style=typography_style,
            visual_quality_score=quality_score,
            insight=insight,
            tags=tags,
        )

    # ── DOM Style Extraction ─────────────────────────────────

    async def _extract_dom_styles(self, page: Any) -> dict[str, Any]:
        """Extract computed styles from the page DOM."""
        return await page.evaluate("""
        () => {
            const styles = {
                colors: [],
                fonts: [],
                hasGradients: false,
                hasBlur: false,
                hasShadows: false,
                hasBorderRadius: false,
                whitespace_ratio: 0,
            };

            // Sample elements
            const elements = document.querySelectorAll(
                'h1, h2, h3, p, a, button, div[class], section, header, nav'
            );
            const sample = Array.from(elements).slice(0, 50);

            sample.forEach(el => {
                const cs = window.getComputedStyle(el);
                styles.colors.push(cs.backgroundColor, cs.color);
                styles.fonts.push(cs.fontFamily);

                if (cs.backgroundImage.includes('gradient')) styles.hasGradients = true;
                if (cs.backdropFilter && cs.backdropFilter !== 'none') styles.hasBlur = true;
                if (cs.boxShadow && cs.boxShadow !== 'none') styles.hasShadows = true;
                if (parseFloat(cs.borderRadius) > 0) styles.hasBorderRadius = true;
            });

            // Whitespace ratio
            const body = document.body;
            const bodyHeight = body.scrollHeight;
            let emptySpace = 0;
            for (let y = 0; y < bodyHeight; y += 100) {
                const el = document.elementFromPoint(window.innerWidth / 2, y);
                if (!el || el === body) emptySpace++;
            }
            styles.whitespace_ratio = emptySpace / Math.ceil(bodyHeight / 100);

            return styles;
        }
        """)

    async def _analyze_colors(
        self, page: Any, dom_styles: dict[str, Any]
    ) -> list[ColorInfo]:
        """Extract and rank dominant colors."""
        color_counts: dict[str, int] = {}

        for color_str in dom_styles.get("colors", []):
            hex_val = self._parse_css_color(color_str)
            if hex_val and hex_val not in ("#00000000", "transparent"):
                color_counts[hex_val] = color_counts.get(hex_val, 0) + 1

        total = sum(color_counts.values()) or 1
        sorted_colors = sorted(color_counts.items(), key=lambda x: -x[1])

        results = []
        for hex_val, count in sorted_colors[:8]:
            freq = count / total
            rgb = self._hex_to_rgb(hex_val)
            name = COLOR_NAMES.get(hex_val.upper(), self._guess_color_name(rgb))
            results.append(ColorInfo(hex_value=hex_val, rgb=rgb, frequency=freq, name=name))

        return results

    def _classify_layout(self, styles: dict[str, Any]) -> str:
        """Classify the page layout style based on extracted features."""
        scores: dict[str, float] = {}

        ws = styles.get("whitespace_ratio", 0)
        if ws > 0.4:
            scores["minimalist"] = 0.7
        if styles.get("hasBlur"):
            scores["glassmorphism"] = 0.8
        if styles.get("hasGradients"):
            scores["gradient-rich"] = 0.6
        if styles.get("hasShadows") and styles.get("hasBorderRadius"):
            scores["flat"] = 0.4  # material-like
        if not styles.get("hasBorderRadius") and styles.get("hasShadows"):
            scores["brutalist"] = 0.5

        if not scores:
            return "general"

        return max(scores, key=scores.get)  # type: ignore[arg-type]

    def _classify_typography(self, styles: dict[str, Any]) -> str:
        """Classify typography style."""
        fonts_raw = " ".join(styles.get("fonts", [])).lower()

        for style, keywords in TYPOGRAPHY_STYLES.items():
            for kw in keywords:
                if kw in fonts_raw:
                    return style

        return "sans-serif-clean"

    def _generate_tags(
        self,
        layout: str,
        typography: str,
        colors: list[ColorInfo],
    ) -> list[str]:
        """Generate trend tags based on analysis."""
        tags = [layout, typography]

        top_colors = colors[:3]
        if top_colors:
            tags.extend(c.name for c in top_colors if c.name)

        # Deduplicate
        return list(dict.fromkeys(tags))

    def _compute_quality_score(
        self, styles: dict[str, Any], colors: list[ColorInfo]
    ) -> float:
        """Compute a visual quality score (1-10)."""
        score = 5.0

        # Reward design sophistication
        if styles.get("hasGradients"):
            score += 0.5
        if styles.get("hasBlur"):
            score += 0.5
        if styles.get("whitespace_ratio", 0) > 0.3:
            score += 1.0

        # Reward color diversity (but not chaos)
        unique_colors = len(colors)
        if 3 <= unique_colors <= 6:
            score += 1.0
        elif unique_colors > 8:
            score -= 0.5

        return round(min(max(score, 1.0), 10.0), 1)

    def _generate_insight(
        self,
        layout: str,
        typography: str,
        colors: list[ColorInfo],
        quality: float,
    ) -> str:
        """Generate a ≤100-char professional visual insight."""
        color_names = ", ".join(c.name for c in colors[:3] if c.name) or "mixed tones"
        insight = (
            f"{layout.replace('-', ' ').title()} layout with {typography.replace('-', ' ')} "
            f"typography. Dominant palette: {color_names}. Quality: {quality}/10."
        )
        return insight[:100]

    # ── Color Utilities ──────────────────────────────────────

    @staticmethod
    def _parse_css_color(value: str) -> str | None:
        """Parse a CSS color string to hex."""
        value = value.strip()
        if value.startswith("rgb"):
            match = re.findall(r"\d+", value)
            if len(match) >= 3:
                r, g, b = int(match[0]), int(match[1]), int(match[2])
                return f"#{r:02X}{g:02X}{b:02X}"
        if value.startswith("#") and len(value) in (4, 7):
            return value.upper()
        return None

    @staticmethod
    def _hex_to_rgb(hex_val: str) -> tuple[int, int, int]:
        """Convert hex color to RGB tuple."""
        hex_val = hex_val.lstrip("#")
        return (int(hex_val[0:2], 16), int(hex_val[2:4], 16), int(hex_val[4:6], 16))

    @staticmethod
    def _guess_color_name(rgb: tuple[int, int, int]) -> str:
        """Guess a color name from RGB values."""
        r, g, b = rgb
        if r > 200 and g > 200 and b > 200:
            return "Light"
        if r < 50 and g < 50 and b < 50:
            return "Dark"
        if r > g and r > b:
            return "Warm"
        if b > r and b > g:
            return "Cool"
        if g > r and g > b:
            return "Green-tone"
        return "Neutral"
