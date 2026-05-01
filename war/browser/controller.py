"""
Browser Controller — Headless browser automation layer.

Uses Playwright to simulate human browsing behavior:
  - Navigate, click, scroll, type
  - Handle popups and login walls
  - Trigger lazy-loaded content
  - Capture screenshots for vision analysis
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

from playwright.async_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    async_playwright,
)

logger = logging.getLogger(__name__)


@dataclass
class BrowserConfig:
    """Configuration for the browser controller."""

    headless: bool = True
    browser_type: str = "chromium"  # chromium | firefox | webkit
    viewport_width: int = 1440
    viewport_height: int = 900
    user_agent: str | None = None
    locale: str = "zh-CN"
    timezone: str = "Asia/Shanghai"
    slow_mo: int = 100  # ms between actions (simulate human speed)
    page_timeout: int = 30_000  # ms
    navigation_timeout: int = 60_000  # ms
    max_scroll_pages: int = 5  # max times to scroll for lazy-load
    screenshot_dir: str = ".war_screenshots"

    # Anti-detection
    stealth_mode: bool = True
    disable_images: bool = False  # set True for faster scraping


class BrowserController:
    """
    High-level browser controller that wraps Playwright with
    human-like browsing behavior and anti-detection features.
    """

    def __init__(self, config: BrowserConfig | None = None) -> None:
        self.config = config or BrowserConfig()
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    # ── Lifecycle ────────────────────────────────────────────

    async def start(self) -> None:
        """Launch browser with anti-detection measures."""
        self._playwright = await async_playwright().start()

        launcher = {
            "chromium": self._playwright.chromium,
            "firefox": self._playwright.firefox,
            "webkit": self._playwright.webkit,
        }.get(self.config.browser_type, self._playwright.chromium)

        self._browser = await launcher.launch(
            headless=self.config.headless,
            slow_mo=self.config.slow_mo,
        )

        context_kwargs: dict[str, Any] = {
            "viewport": {
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            },
            "locale": self.config.locale,
            "timezone_id": self.config.timezone,
        }

        if self.config.user_agent:
            context_kwargs["user_agent"] = self.config.user_agent

        if self.config.disable_images:
            context_kwargs["resource_block"] = ["image"]

        self._context = await self._browser.new_context(**context_kwargs)
        self._context.set_default_timeout(self.config.page_timeout)
        self._context.set_default_navigation_timeout(self.config.navigation_timeout)

        # Stealth: override navigator.webdriver
        if self.config.stealth_mode:
            await self._context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )

        self._page = await self._context.new_page()
        logger.info("Browser started: %s (headless=%s)", self.config.browser_type, self.config.headless)

    async def stop(self) -> None:
        """Gracefully shut down the browser."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("Browser stopped")

    async def __aenter__(self) -> "BrowserController":
        await self.start()
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.stop()

    @property
    def page(self) -> Page:
        if self._page is None:
            raise RuntimeError("Browser not started. Call start() first.")
        return self._page

    # ── Navigation ───────────────────────────────────────────

    async def goto(self, url: str, wait_until: str = "domcontentloaded") -> str:
        """Navigate to a URL and return the page title."""
        resp = await self.page.goto(url, wait_until=wait_until)
        title = await self.page.title()
        status = resp.status if resp else "N/A"
        logger.info("Navigated to %s — status=%s title=%s", url, status, title)
        return title

    async def go_back(self) -> str:
        """Go back in browser history and return the page title."""
        await self.page.go_back(wait_until="domcontentloaded")
        title = await self.page.title()
        logger.info("Went back — now at: %s", title)
        return title

    # ── Human-like Interaction ───────────────────────────────

    async def click(self, selector: str, *, delay: int = 50) -> None:
        """Click an element with human-like delay."""
        await self.page.click(selector, delay=delay)
        logger.debug("Clicked: %s", selector)

    async def type_text(self, selector: str, text: str, *, delay: int = 80) -> None:
        """Type text character-by-character to simulate human input."""
        await self.page.fill(selector, "")
        await self.page.type(selector, text, delay=delay)
        logger.debug("Typed '%s' into %s", text, selector)

    async def scroll_down(self, pixels: int = 800, pause: float = 1.0) -> None:
        """Scroll down to trigger lazy-loaded content."""
        await self.page.evaluate(f"window.scrollBy(0, {pixels})")
        await asyncio.sleep(pause)
        logger.debug("Scrolled down %dpx", pixels)

    async def scroll_to_bottom(self) -> None:
        """Scroll to the bottom of the page, triggering all lazy-load content."""
        prev_height = 0
        for i in range(self.config.max_scroll_pages):
            await self.scroll_down()
            curr_height = await self.page.evaluate("document.body.scrollHeight")
            if curr_height == prev_height:
                logger.debug("Reached page bottom after %d scrolls", i + 1)
                break
            prev_height = curr_height

    async def press_key(self, key: str) -> None:
        """Press a keyboard key (e.g., Enter, Escape, Tab)."""
        await self.page.keyboard.press(key)
        logger.debug("Pressed key: %s", key)

    # ── Popup & Login Wall Handling ──────────────────────────

    async def dismiss_popup(self) -> bool:
        """
        Attempt to close common popup / modal / login-wall patterns.
        Returns True if a close button was found and clicked.
        """
        close_selectors = [
            '[class*="close"]',
            '[class*="modal"] [class*="close"]',
            '[aria-label="Close"]',
            '[aria-label="关闭"]',
            'button:has-text("跳过")',
            'button:has-text("Skip")',
            'button:has-text("关闭")',
            'button:has-text("Close")',
            '[class*="dismiss"]',
            '[class*="overlay"] [class*="close"]',
            'svg[class*="close"]',
            '.login-modal [class*="close"]',
        ]

        for sel in close_selectors:
            try:
                locator = self.page.locator(sel).first
                if await locator.is_visible(timeout=500):
                    await locator.click()
                    await asyncio.sleep(0.5)
                    logger.info("Dismissed popup with selector: %s", sel)
                    return True
            except Exception:
                continue

        logger.debug("No popup detected")
        return False

    async def try_bypass_login_wall(self) -> bool:
        """
        Try strategies to bypass login walls without authenticating.
        """
        # Strategy 1: dismiss popup
        if await self.dismiss_popup():
            return True

        # Strategy 2: press Escape
        await self.press_key("Escape")
        await asyncio.sleep(0.5)

        # Strategy 3: remove overlay via JS
        await self.page.evaluate("""
            document.querySelectorAll(
                '[class*="overlay"], [class*="modal"], [class*="login-wall"]'
            ).forEach(el => el.remove());
        """)

        logger.info("Attempted login-wall bypass")
        return True

    # ── Data Extraction ──────────────────────────────────────

    async def get_page_content(self) -> str:
        """Get the full HTML content of the current page."""
        return await self.page.content()

    async def get_text_content(self) -> str:
        """Get visible text content of the page."""
        return await self.page.evaluate("document.body.innerText")

    async def query_selector_all(self, selector: str) -> list[dict[str, Any]]:
        """Extract text and attributes from all matching elements."""
        elements = await self.page.query_selector_all(selector)
        results = []
        for el in elements:
            text = (await el.inner_text()).strip()
            href = await el.get_attribute("href") or ""
            results.append({"text": text, "href": href})
        return results

    async def screenshot(self, path: str | None = None, full_page: bool = False) -> bytes:
        """Take a screenshot of the current page."""
        if path:
            return await self.page.screenshot(path=path, full_page=full_page)
        return await self.page.screenshot(full_page=full_page)

    # ── Search Helper ────────────────────────────────────────

    async def search(
        self,
        query: str,
        *,
        search_url_template: str = "https://www.google.com/search?q={query}",
        search_input_selector: str = 'input[name="q"]',
        submit: bool = True,
    ) -> str:
        """
        Navigate to a search page, type the query, and optionally submit.
        Returns the resulting page title.
        """
        url = search_url_template.format(query=query)
        await self.goto(url)

        try:
            await self.type_text(search_input_selector, query)
            if submit:
                await self.press_key("Enter")
                await self.page.wait_for_load_state("domcontentloaded")
        except Exception as e:
            logger.warning("Search input failed: %s — relying on URL params", e)

        # Dismiss any popup that appears after search
        await self.dismiss_popup()

        return await self.page.title()
