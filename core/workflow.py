"""
Workflow executor: runs site-specific automation from YAML config.
"""

import yaml
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime

from .browser import Browser
from .actions import click, type_text, wait_for, navigate, wait_seconds
from .selector import Selector
from ..utils.logger import get_logger
from ..utils.notification import send_notification

logger = get_logger(__name__)


class Step:
    """Represents a single workflow step."""

    def __init__(self, config: Dict[str, Any]):
        self.action = config.get('action')
        self.selector = config.get('selector')
        self.value = config.get('value')  # text to type, url to navigate, etc.
        self.wait_for = config.get('wait_for', False)  # wait after step
        self.delay_min = config.get('delay_min', 0.5)
        self.delay_max = config.get('delay_max', 2.0)
        self.condition = config.get('if')  # conditional execution
        self.retries = config.get('retries', 3)

    def should_run(self, context: Dict[str, Any]) -> bool:
        """Check if step should run based on condition."""
        if not self.condition:
            return True
        # Simple condition: check context variable is True/truthy
        var_name = self.condition.get('var')
        expected = self.condition.get('equals')
        if var_name:
            actual = context.get(var_name)
            return actual == expected
        return True

    def __repr__(self):
        return f"Step(action={self.action}, selector={self.selector})"


class Workflow:
    """
    Execute a workflow defined in YAML.
    Supports: navigate, click, type, wait, screenshot, custom function.
    """

    def __init__(self, config_path: str, context: Optional[Dict[str, Any]] = None):
        """
        Args:
            config_path: Path to YAML configuration file
            context: Initial context variables (credentials, URLs, etc.)
        """
        self.config_path = Path(config_path)
        with open(self.config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.context = context or {}
        self.context.update(self.config.get('variables', {}))
        self.browser: Optional[Browser] = None
        self.results: List[Dict[str, Any]] = []
        self.approval_required = self.config.get('approval_required', False)
        self.notify_on_completion = self.config.get('notify_on_completion', False)

        logger.info(f"Workflow loaded: {self.config.get('name', 'Unnamed')}")

    def substitute(self, template: str) -> str:
        """Replace {{var}} placeholders with context values."""
        if not template:
            return template
        for key, value in self.context.items():
            placeholder = f"{{{{{key}}}}}"
            if placeholder in template:
                template = template.replace(placeholder, str(value))
        return template

    def get_selector(self, selector_config: Any) -> Selector:
        """Convert selector config (string or dict) to Selector object."""
        if isinstance(selector_config, str):
            return Selector(css=selector_config)
        elif isinstance(selector_config, dict):
            return Selector(
                css=selector_config.get('css'),
                xpath=selector_config.get('xpath'),
                text=selector_config.get('text'),
                id=selector_config.get('id'),
                class_name=selector_config.get('class'),
                timeout=selector_config.get('timeout', 30)
            )
        else:
            raise ValueError(f"Invalid selector config: {selector_config}")

    def run_step(self, step_config: Dict[str, Any]) -> Any:
        """Execute a single step."""
        step = Step(step_config)

        if not step.should_run(self.context):
            logger.info(f"Skipping step (condition): {step.action}")
            return None

        logger.info(f"Running step: {step.action}")

        try:
            if step.action == 'navigate':
                url = self.substitute(step.value)
                navigate(self.browser, url)
                result = True

            elif step.action == 'click':
                selector = self.get_selector(self.substitute(step.selector))
                click(self.browser, selector)
                result = True

            elif step.action == 'type':
                selector = self.get_selector(self.substitute(step.selector))
                text = self.substitute(step.value)
                type_text(self.browser, selector, text)
                result = True

            elif step.action == 'wait_for':
                selector = self.get_selector(self.substitute(step.selector))
                wait_for(self.browser, selector, appear=step.value != 'false')
                result = True

            elif step.action == 'wait':
                seconds = float(step.value) if step.value else 1.0
                wait_seconds(seconds)
                result = True

            elif step.action == 'screenshot':
                path = self.browser.screenshot()
                result = path

            elif step.action == 'save_cookies':
                self.browser.save_cookies()
                result = True

            elif step.action == 'load_cookies':
                self.browser.load_cookies()
                result = True

            elif step.action == 'script':
                # Execute arbitrary JavaScript
                js = self.substitute(step.value)
                result = self.browser.execute_script(js)

            elif step.action == 'extract':
                # Extract data from page and store in context
                selector = self.get_selector(self.substitute(step.selector))
                element = find_element_safely(self.browser, selector)
                var_name = step.value  # store in context[var_name]
                self.context[var_name] = element.text
                result = element.text

            elif step.action == 'loop':
                # Loop over items (requires 'over' selector list and nested steps)
                over_selector = self.get_selector(self.substitute(step.selector))
                items = self.browser.find_elements(over_selector.by, over_selector.value)
                results = []
                for idx, item in enumerate(items):
                    logger.info(f"Processing item {idx + 1}/{len(items)}")
                    # Loop context: current item, index
                    loop_context = {
                        'item': item,
                        'index': idx,
                        'total': len(items)
                    }
                    # Execute nested steps
                    for sub_step in step.get('steps', []):
                        # Modify sub_step to use loop_context
                        # Simplified: just run sub-step with current item context
                        # For real implementation, would need to re-find sub-elements relative to item
                        pass
                result = results

            elif callable(step.action):
                # Custom function passed in context
                func = self.context.get(step.action)
                if func:
                    result = func(self.browser, self.context, step)
                else:
                    raise ValueError(f"Function '{step.action}' not found in context")

            else:
                raise ValueError(f"Unknown action: {step.action}")

            # Post-step delay
            if step.wait_for:
                human_delay(step.delay_min, step.delay_max)

            return result

        except Exception as e:
            logger.error(f"Step failed: {step.action} — {e}")
            raise

    def run(self, require_approval: bool = None) -> Dict[str, Any]:
        """
        Run the entire workflow.

        Args:
            require_approval: Override config setting; if True, ask user before each critical step.

        Returns:
            Dict with results and final context.
        """
        require_approval = require_approval if require_approval is not None else self.approval_required

        logger.info("=" * 60)
        logger.info(f"Starting workflow: {self.config.get('name')}")
        logger.info("=" * 60)

        session_id = self.config.get('session_id', f"workflow_{int(time.time())}")
        self.context['session_id'] = session_id

        steps = self.config.get('steps', [])

        with Browser(headless=self.config.get('headless', True)) as browser:
            self.browser = browser

            for idx, step_config in enumerate(steps):
                step_num = idx + 1
                logger.info(f"\n{'='*20} Step {step_num}/{len(steps)} {'='*20}")

                # Approval gate
                if require_approval and step_config.get('approval', False):
                    self._request_approval(step_config, step_num)

                try:
                    result = self.run_step(step_config)
                    self.results.append({
                        'step': step_num,
                        'action': step_config.get('action'),
                        'success': True,
                        'result': result,
                        'timestamp': time.time()
                    })
                except Exception as e:
                    self.results.append({
                        'step': step_num,
                        'action': step_config.get('action'),
                        'success': False,
                        'error': str(e),
                        'timestamp': time.time()
                    })
                    logger.error(f"Workflow failed at step {step_num}")
                    break

        # Final notification
        if self.notify_on_completion:
            success_count = sum(1 for r in self.results if r['success'])
            message = f"Workflow {self.config.get('name')} completed: {success_count}/{len(steps)} steps succeeded"
            send_notification(message)

        logger.info("=" * 60)
        logger.info("Workflow finished")
        logger.info("=" * 60)

        return {
            'workflow': self.config.get('name'),
            'success': all(r['success'] for r in self.results),
            'results': self.results,
            'context': self.context
        }

    def _request_approval(self, step_config: Dict[str, Any], step_num: int):
        """Ask user for approval before executing a step."""
        print(f"\n[APPROVAL NEEDED] Step {step_num}: {step_config.get('action')}")
        if step_config.get('description'):
            print(f"  Description: {step_config['description']}")
        print("  Approve? (y/n/skip-all): ", end='')
        response = input().lower().strip()
        if response == 'n':
            raise Exception("Step rejected by user")
        elif response == 'skip-all':
            self.approval_required = False


def load_workflow(config_path: str, context: Optional[Dict] = None) -> Workflow:
    """Convenience function to load a workflow."""
    return Workflow(config_path, context)
