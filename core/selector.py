"""
Element selector strategies: CSS, XPath, text, combined.
Handles dynamic classes and fallback selectors.
"""

import re
from typing import List, Optional, Union
from selenium.webdriver.common.by import By

from ..utils.logger import get_logger

logger = get_logger(__name__)


class Selector:
    """
    Smart selector that tries multiple strategies.
    """

    def __init__(
        self,
        css: Optional[str] = None,
        xpath: Optional[str] = None,
        text: Optional[str] = None,
        id: Optional[str] = None,
        class_name: Optional[str] = None,
        multiple: bool = False,
        timeout: int = 30
    ):
        self.css = css
        self.xpath = xpath
        self.text = text
        self.id = id
        self.class_name = class_name
        self.multiple = multiple
        self.timeout = timeout

    def build_xpath_from_text(self, text: str) -> str:
        """Build XPath to find element containing exact text."""
        return f"//*[text()='{text}']"

    def build_xpath_from_class(self, class_name: str, partial: bool = False) -> str:
        """Build XPath for class match."""
        if partial:
            return f"//*[contains(@class, '{class_name}')]"
        return f"//*[@class='{class_name}']"

    def to_list(self) -> List[str]:
        """Convert to list of selector strings for trying."""
        selectors = []
        if self.css:
            selectors.append((By.CSS_SELECTOR, self.css))
        if self.id:
            selectors.append((By.ID, self.id))
        if self.class_name:
            selectors.append((By.CLASS_NAME, self.class_name))
        if self.xpath:
            selectors.append((By.XPATH, self.xpath))
        if self.text:
            selectors.append((By.XPATH, self.build_xpath_from_text(self.text)))
        return selectors

    def __str__(self):
        return f"Selector(css={self.css}, xpath={self.xpath}, text={self.text}, multiple={self.multiple})"


def find_element_safely(browser, selector: Union[Selector, str, tuple], timeout: int = 30):
    """
    Find element trying multiple strategies.

    Args:
        browser: Browser instance
        selector: Selector object, string (CSS) or tuple (by, value)
        timeout: Max time to wait

    Returns:
        WebElement or None
    """
    if isinstance(selector, str):
        # Assume CSS selector
        selector = Selector(css=selector)
    elif isinstance(selector, tuple):
        by, value = selector
        return browser.find_element(by, value, timeout)

    for by, value in selector.to_list():
        try:
            logger.debug(f"Trying selector: {by} = {value}")
            return browser.find_element(by, value, timeout)
        except Exception as e:
            logger.debug(f"Selector failed: {value} — {e}")
            continue

    raise Exception(f"Element not found with any selector: {selector}")
