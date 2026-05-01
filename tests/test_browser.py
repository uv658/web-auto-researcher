"""
Tests for the Browser Controller.
"""

import pytest
from war.browser.controller import BrowserConfig, BrowserController


def test_browser_config_defaults():
    config = BrowserConfig()
    assert config.headless is True
    assert config.browser_type == "chromium"
    assert config.viewport_width == 1440
    assert config.viewport_height == 900
    assert config.stealth_mode is True
    assert config.slow_mo == 100


def test_browser_config_custom():
    config = BrowserConfig(
        headless=False,
        browser_type="firefox",
        viewport_width=1920,
        viewport_height=1080,
        disable_images=True,
    )
    assert config.headless is False
    assert config.browser_type == "firefox"
    assert config.disable_images is True


def test_browser_controller_not_started():
    ctrl = BrowserController()
    with pytest.raises(RuntimeError, match="Browser not started"):
        _ = ctrl.page
