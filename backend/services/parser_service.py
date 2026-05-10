"""Selenium-based website parser with Chrome screenshots."""
from __future__ import annotations

import asyncio
import base64
import logging
import time
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from backend.config import settings

logger = logging.getLogger("competitor_monitor.parser")


class ParserService:
    """Open a website in Chrome, extract basic text, and capture a screenshot."""

    def __init__(self) -> None:
        self.timeout = settings.parser_timeout
        self._executor = ThreadPoolExecutor(max_workers=2)
        logger.info("Parser service init: timeout=%ss", self.timeout)

    def get_competitor_urls(self) -> list[str]:
        """Return competitor URLs configured for automatic demo parsing."""
        return settings.competitor_urls

    def _create_driver(self) -> webdriver.Chrome:
        logger.info("Creating Selenium Chrome driver")
        options = Options()
        options.page_load_strategy = "eager"
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1280,720")
        options.add_argument(f"--user-agent={settings.parser_user_agent}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=options)

    def _extract_page_content(
        self,
        driver: webdriver.Chrome,
        started_at: float,
        partial: bool = False,
    ) -> tuple[str | None, str | None, str | None, bytes | None, str | None]:
        logger.info("Waiting for body element")
        WebDriverWait(driver, self.timeout).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(2)

        title = driver.title.strip() if driver.title else None
        logger.info("Extracted title: %s", title)

        h1 = None
        try:
            h1_text = driver.find_element(By.TAG_NAME, "h1").text
            h1 = h1_text.strip() if h1_text else None
        except Exception:
            logger.info("No h1 found")
        logger.info("Extracted h1: %s", h1)

        first_paragraph = None
        paragraphs = driver.find_elements(By.TAG_NAME, "p")
        logger.info("Found paragraphs: %s", len(paragraphs))
        for index, paragraph in enumerate(paragraphs):
            text = paragraph.text.strip() if paragraph.text else ""
            if len(text) > 50:
                first_paragraph = text[:500]
                logger.info("Selected paragraph #%s: %s", index, first_paragraph[:100])
                break

        screenshot_bytes = driver.get_screenshot_as_png()
        logger.info("Captured screenshot: %.1f KB", len(screenshot_bytes) / 1024)
        logger.info("Selenium parse finished in %.2fs", time.time() - started_at)

        error = None
        if partial:
            error = "Страница загружалась дольше обычного, поэтому анализ выполнен по уже доступному содержимому."
        return title, h1, first_paragraph, screenshot_bytes, error

    def _parse_sync(
        self, url: str
    ) -> tuple[str | None, str | None, str | None, bytes | None, str | None]:
        driver = None
        started_at = time.time()
        logger.info("Starting Selenium parse: %s", url)

        try:
            driver = self._create_driver()
            driver.set_page_load_timeout(self.timeout)

            logger.info("Opening page in Chrome")
            driver.get(url)
            return self._extract_page_content(driver, started_at)

        except TimeoutException:
            logger.exception("Page load timeout")
            if driver:
                try:
                    logger.info("Stopping page load and trying partial extraction")
                    driver.execute_script("window.stop();")
                    return self._extract_page_content(driver, started_at, partial=True)
                except Exception:
                    logger.exception("Partial extraction after timeout failed")
            return None, None, None, None, "Превышено время ожидания загрузки страницы"
        except WebDriverException as exc:
            error_msg = str(exc)
            logger.exception("Selenium WebDriver error")
            if "net::ERR_NAME_NOT_RESOLVED" in error_msg:
                return None, None, None, None, "Не удалось найти сайт по указанному адресу"
            if "net::ERR_CONNECTION_REFUSED" in error_msg:
                return None, None, None, None, "Соединение отклонено сервером"
            if "net::ERR_CONNECTION_TIMED_OUT" in error_msg:
                return None, None, None, None, "Превышено время ожидания соединения"
            return None, None, None, None, f"Ошибка браузера: {error_msg[:200]}"
        except Exception as exc:
            logger.exception("Unexpected parser error")
            return None, None, None, None, f"Ошибка при загрузке страницы: {str(exc)[:200]}"
        finally:
            if driver:
                driver.quit()
                logger.info("Chrome driver closed")

    async def parse_url(
        self, url: str
    ) -> tuple[str | None, str | None, str | None, bytes | None, str | None]:
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        logger.info("Scheduling parse task for URL: %s", url)
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self._executor, self._parse_sync, url)

    async def parse_competitor_sites(
        self,
    ) -> list[tuple[str, str | None, str | None, str | None, bytes | None, str | None]]:
        """Collect parsed data for all configured competitor sites."""
        urls = self.get_competitor_urls()
        logger.info("Starting configured competitor parsing: %s urls", len(urls))
        results = []
        for url in urls:
            title, h1, first_paragraph, screenshot_bytes, error = await self.parse_url(url)
            results.append((url, title, h1, first_paragraph, screenshot_bytes, error))
        return results

    def screenshot_to_base64(self, screenshot_bytes: bytes) -> str:
        encoded = base64.b64encode(screenshot_bytes).decode("utf-8")
        logger.info("Screenshot encoded to base64: %s chars", len(encoded))
        return encoded

    async def close(self) -> None:
        logger.info("Shutting down parser executor")
        self._executor.shutdown(wait=False)


parser_service = ParserService()
