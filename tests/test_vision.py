"""
Tests for the Vision Analyzer.
"""

from war.vision.analyzer import VisionAnalyzer


def test_parse_css_color_rgb():
    analyzer = VisionAnalyzer()
    assert analyzer._parse_css_color("rgb(255, 128, 0)") == "#FF8000"
    assert analyzer._parse_css_color("rgba(0, 0, 0, 1)") == "#000000"


def test_parse_css_color_hex():
    analyzer = VisionAnalyzer()
    assert analyzer._parse_css_color("#FF6B6B") == "#FF6B6B"
    assert analyzer._parse_css_color("#fff") == "#FFF"


def test_parse_css_color_invalid():
    analyzer = VisionAnalyzer()
    assert analyzer._parse_css_color("transparent") is None
    assert analyzer._parse_css_color("inherit") is None


def test_hex_to_rgb():
    analyzer = VisionAnalyzer()
    assert analyzer._hex_to_rgb("#FF8000") == (255, 128, 0)
    assert analyzer._hex_to_rgb("#000000") == (0, 0, 0)


def test_guess_color_name():
    analyzer = VisionAnalyzer()
    assert analyzer._guess_color_name((220, 220, 220)) == "Light"
    assert analyzer._guess_color_name((20, 20, 20)) == "Dark"
    assert analyzer._guess_color_name((200, 50, 50)) == "Warm"
    assert analyzer._guess_color_name((50, 50, 200)) == "Cool"
