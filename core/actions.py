"""
High-level user actions built on Browser API.
Combines steps, adds retries and validation.
"""

import time
from typing import Optional, Dict, Any
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from .browser import Browser
from .selector import Selector, find_element_safely
from ..utils.human import human_delay, human_typing
from ..utils.logger import get_logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = get_logger(__name__)


class Action:
    """Base class for actions with retry capability."""

    def __init__(self, browser: Browser, max_retries: int = 3):
        self.browser = browser
        self.max_retries = max_retries

    def execute(self, *args, **kwargs):
        """Execute with retry on transient errors."""
        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            retry=retry_if_exception_type((TimeoutException, NoSuchElementException)),
            before_sleep=lambda retry_state: logger.warning(
                f"Retry {retry_state.attempt_number} for {self.__class__.__name__}"
            )
        )
        def _execute():
            return self._do(*args, **kwargs)

        return _execute()

    def _do(self, *args, **kwargs):
        raise NotImplementedError


class ClickAction(Action):
    """Click on element using selector."""

    def __init__(self, browser: Browser, selector: Selector):
        super().__init__(browser)
        self.selector = selector

    def _do(self):
        element = find_element_safely(self.browser, self.selector)
        self.browser.scroll_into_view(element)
        human_delay(0.5, 1.5)
        element.click()
        human_delay(0.3, 1.0)
        return True


class TypeAction(Action):
    """Type text into input field."""

    def __init__(self, browser: Browser, selector: Selector, text: str, clear: bool = True):
        super().__init__(browser)
        self.selector = selector
        self.text = text
        self.clear = clear

    def _do(self):
        element = find_element_safely(self.browser, self.selector)
        if self.clear:
            element.clear()
            human_delay(0.2, 0.5)
        human_typing(element, self.text)
        human_delay(0.3, 1.0)
        return True


class WaitForElementAction(Action):
    """Wait for element to appear (or disappear)."""

    def __init__(self, browser: Browser, selector: Selector, appear: bool = True):
        super().__init__(browser)
        self.selector = selector
        self.appear = appear

    def _do(self):
        timeout = self.selector.timeout or 30
        if self.appear:
            find_element_safely(self.browser, self.selector, timeout=timeout)
        else:
            # Wait for disappearance
            from selenium.webdriver.support import expected_conditions as EC
            element = find_element_safely(self.browser, self.selector, timeout=timeout)
            WebDriverWait(self.browser.driver, timeout).until(
                EC.invisibility_of_element(element)
            )
        return True


class NavigateAction(Action):
    """Navigate to URL."""

    def __init__(self, browser: Browser, url: str):
        super().__init__(browser)
        self.url = url

    def _do(self):
        self.browser.goto(self.url)
        return True


class WaitAction(Action):
    """Simple wait between actions."""

    def __init__(self, browser: Browser, seconds: float):
        super().__init__(browser)
        self.seconds = seconds

    def _do(self):
        time.sleep(self.seconds)
        return True


# Convenience functions
def click(browser: Browser, selector: Selector):
    return ClickAction(browser, selector).execute()


def type_text(browser: Browser, selector: Selector, text: str, clear: bool = True):
    return TypeAction(browser, selector, text, clear).execute()


def wait_for(browser: Browser, selector: Selector, appear: bool = True):
    return WaitForElementAction(browser, selector, appear).execute()


def navigate(browser: Browser, url: str):
    return NavigateAction(browser, url).execute()


def wait_seconds(seconds: float):
    return WaitAction(browser, seconds).execute()
