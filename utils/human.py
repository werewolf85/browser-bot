"""
Human-like interaction utilities.
Adds realistic delays, typing simulation, and randomized actions.
"""

import time
import random
from typing import Optional

from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement

from .logger import get_logger

logger = get_logger(__name__)


def human_delay(min_sec: float = 0.5, max_sec: float = 2.0) -> None:
    """
    Sleep for a random duration within range to simulate human pause.
    Uses exponential distribution for more natural variation.
    """
    delay = random.uniform(min_sec, max_sec)
    logger.debug(f"Human delay: {delay:.2f}s")
    time.sleep(delay)


def human_typing(
    element: WebElement,
    text: str,
    min_delay: int = 50,
    max_delay: int = 200,
    random_chars: bool = True
) -> None:
    """
    Type text character by character with human-like delays.

    Args:
        element: WebElement to type into
        text: Text to type
        min_delay: Minimum ms between keystrokes
        max_delay: Maximum ms between keystrokes
        random_chars: Occasionally type wrong char then backspace (more human)
    """
    for char in text:
        # Occasionally simulate typo
        if random_chars and random.random() < 0.03:  # 3% chance
            wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
            element.send_keys(wrong_char)
            time.sleep(random.uniform(0.1, 0.3))
            element.send_keys(Keys.BACK_SPACE)
            time.sleep(random.uniform(0.2, 0.5))

        element.send_keys(char)
        delay_ms = random.randint(min_delay, max_delay) / 1000.0
        time.sleep(delay_ms)


def human_scroll(element: Optional[WebElement] = None, amount: int = 300) -> None:
    """
    Simulate smooth human scrolling.
    """
    # Not implementing here; use browser.scroll_into_view directly
    pass


def random_mouse_move(browser, x_range: tuple = (100, 500), y_range: tuple = (100, 500)):
    """
    Move mouse to random position within viewport (requires JavaScript execution).
    """
    x = random.randint(*x_range)
    y = random.randint(*y_range)
    browser.execute_script(f"window.scrollTo({x}, {y})")
    human_delay(0.3, 0.8)
