"""
Browser management with Selenium + undetected-chromedriver.
Supports persistent sessions, cookies, screenshots, and human-like delays.
"""

import os
import time
import random
from pathlib import Path
from typing import Optional, Dict, Any

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from ..utils.human import human_delay, human_typing
from ..utils.storage import ensure_dirs, get_cookie_path, get_session_path
from .logger import get_logger

logger = get_logger(__name__)


class Browser:
    def __init__(
        self,
        headless: bool = True,
        user_data_dir: Optional[str] = None,
        session_id: Optional[str] = None,
        driver_executable_path: Optional[str] = None,
    ):
        """
        Initialize browser instance.

        Args:
            headless: Run in headless mode (no UI)
            user_data_dir: Chrome user data directory for persistent profile
            session_id: Unique session identifier (for storing cookies/sessions)
            driver_executable_path: Path to chromedriver binary (optional)
        """
        self.headless = headless
        self.user_data_dir = user_data_dir
        self.session_id = session_id or f"session_{int(time.time())}"
        self.driver_executable_path = driver_executable_path

        self.driver: Optional[uc.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.default_timeout = 30

        ensure_dirs()

    def start(self) -> None:
        """Launch Chrome browser with undetected-chromedriver."""
        logger.info(f"Starting browser (headless={self.headless})")

        options = uc.ChromeOptions()

        if self.headless:
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")
        else:
            options.add_argument("--start-maximized")

        # Basic stealth options
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins-discovery")

        # User data dir for persistence
        if self.user_data_dir:
            options.add_argument(f"--user-data-dir={self.user_data_dir}")

        # Set user agent (can be customized)
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        try:
            self.driver = uc.Chrome(
                options=options,
                driver_executable_path=self.driver_executable_path,
                version_main=None,  # auto-detect
            )
            self.wait = WebDriverWait(self.driver, self.default_timeout)
            self.driver.implicitly_wait(5)
            logger.info("Browser started successfully")
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise

    def stop(self) -> None:
        """Close browser gracefully."""
        if self.driver:
            logger.info("Stopping browser")
            try:
                self.driver.quit()
            except Exception as e:
                logger.warning(f"Error during browser stop: {e}")
            finally:
                self.driver = None
                self.wait = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()

    # Navigation
    def goto(self, url: str) -> None:
        """Navigate to URL."""
        logger.info(f"Navigating to: {url}")
        self.driver.get(url)
        human_delay(1, 2)  # wait for page to load

    def get_current_url(self) -> str:
        """Get current browser URL."""
        return self.driver.current_url

    def get_page_source(self) -> str:
        """Get HTML source of current page."""
        return self.driver.page_source

    def refresh(self) -> None:
        """Refresh current page."""
        self.driver.refresh()
        human_delay(1, 2)

    def back(self) -> None:
        """Go back in history."""
        self.driver.back()
        human_delay(1, 2)

    def forward(self) -> None:
        """Go forward in history."""
        self.driver.forward()
        human_delay(1, 2)

    # Element finding
    def find_element(self, by: By, value: str, timeout: Optional[int] = None):
        """Find single element with wait."""
        timeout = timeout or self.default_timeout
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_element_located((by, value)))

    def find_elements(self, by: By, value: str, timeout: Optional[int] = None):
        """Find multiple elements with wait."""
        timeout = timeout or self.default_timeout
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_all_elements_located((by, value)))

    def click(self, by: By, value: str, timeout: Optional[int] = None) -> None:
        """Click element with human-like delay and scroll into view."""
        timeout = timeout or self.default_timeout
        element = self.find_element(by, value, timeout)
        self.scroll_into_view(element)
        human_delay(0.5, 1.5)
        element.click()
        human_delay(0.3, 1.0)  # post-click delay

    def type_text(
        self, by: By, value: str, text: str, clear: bool = True
    ) -> None:
        """Type text into input with human-like typing simulation."""
        element = self.find_element(by, value)
        if clear:
            element.clear()
            human_delay(0.2, 0.5)
        human_typing(element, text)
        human_delay(0.3, 1.0)

    def get_text(self, by: By, value: str, timeout: Optional[int] = None) -> str:
        """Get text content of element."""
        element = self.find_element(by, value, timeout)
        return element.text

    def get_attribute(
        self, by: By, value: str, attr: str, timeout: Optional[int] = None
    ) -> str:
        """Get attribute value of element."""
        element = self.find_element(by, value, timeout)
        return element.get_attribute(attr)

    def scroll_into_view(self, element) -> None:
        """Scroll element into view."""
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        human_delay(0.3, 0.8)

    def scroll_to_bottom(self, pause: float = 1.0) -> None:
        """Scroll to bottom of page (for infinite scroll)."""
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        while True:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause)
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

    # Cookies & Sessions
    def save_cookies(self, path: Optional[str] = None) -> None:
        """Save cookies to file."""
        path = path or get_cookie_path(self.session_id)
        cookies = self.driver.get_cookies()
        import json
        with open(path, 'w') as f:
            json.dump(cookies, f)
        logger.info(f"Cookies saved to {path}")

    def load_cookies(self, path: Optional[str] = None) -> None:
        """Load cookies from file."""
        path = path or get_cookie_path(self.session_id)
        if not os.path.exists(path):
            logger.warning(f"Cookie file not found: {path}")
            return
        import json
        with open(path, 'r') as f:
            cookies = json.load(f)
        for cookie in cookies:
            try:
                self.driver.add_cookie(cookie)
            except Exception as e:
                logger.warning(f"Failed to add cookie: {e}")
        logger.info(f"Cookies loaded from {path}")

    def is_logged_in(self, check_selector: str) -> bool:
        """
        Check if user is logged in by looking for an element that only appears when logged in.
        Returns True if element found, False otherwise.
        """
        try:
            self.find_element(By.CSS_SELECTOR, check_selector, timeout=3)
            return True
        except (TimeoutException, WebDriverException):
            return False

    # Screenshots
    def screenshot(self, path: Optional[str] = None) -> str:
        """Take screenshot and save to file."""
        if path is None:
            timestamp = int(time.time())
            path = os.path.join(
                os.getenv('SCREENSHOTS_DIR', './data/screenshots'),
                f"screenshot_{self.session_id}_{timestamp}.png"
            )
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.driver.save_screenshot(path)
        logger.info(f"Screenshot saved: {path}")
        return path

    # JavaScript execution
    def execute_script(self, script: str, *args):
        """Execute JavaScript in browser context."""
        return self.driver.execute_script(script, *args)

    def execute_js(self, code: str):
        """Alias for execute_script with human-friendly error handling."""
        try:
            return self.driver.execute_script(code)
        except Exception as e:
            logger.error(f"JS execution error: {e}")
            raise

    def wait_for_element(
        self, by: By, value: str, timeout: Optional[int] = None, visible: bool = False
    ):
        """Wait for element to be present (and optionally visible)."""
        timeout = timeout or self.default_timeout
        condition = EC.visibility_of_element_located if visible else EC.presence_of_element_located
        return WebDriverWait(self.driver, timeout).until(condition((by, value)))

    def wait_for_url_contains(self, fragment: str, timeout: Optional[int] = None):
        """Wait until URL contains specific fragment."""
        timeout = timeout or self.default_timeout
        WebDriverWait(self.driver, timeout).until(
            EC.url_contains(fragment)
        )

    def wait_for_page_load(self, old_url: Optional[str] = None, timeout: int = 30):
        """Wait for page navigation to complete (URL changes)."""
        if old_url is None:
            old_url = self.driver.current_url
        WebDriverWait(self.driver, timeout).until(
            EC.url_changes(old_url)
        )

    def get_cookies_dict(self) -> Dict[str, Any]:
        """Return cookies as dict (name -> value)."""
        return {cookie['name']: cookie['value'] for cookie in self.driver.get_cookies()}

    def delete_all_cookies(self) -> None:
        """Clear all cookies."""
        self.driver.delete_all_cookies()
        logger.info("All cookies deleted")
