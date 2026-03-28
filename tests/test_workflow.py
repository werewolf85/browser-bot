"""
Basic tests for browser-bot components.
"""

import pytest
from pathlib import Path

from core.workflow import Workflow
from core.selector import Selector


def test_workflow_load():
    """Test that a workflow can be loaded from YAML."""
    wf = Workflow('examples/gmail_sender.yaml', context={'email': 'test@example.com'})
    assert wf.config['name'] == 'Gmail Sender Example'
    assert wf.context['email'] == 'test@example.com'


def test_selector_creation():
    """Test Selector object creation."""
    sel = Selector(css='.btn-primary')
    assert len(sel.to_list()) == 1

    sel2 = Selector(xpath="//button[@id='submit']")
    assert len(sel2.to_list()) == 1

    sel3 = Selector(css='.item', xpath="//div")
    assert len(sel3.to_list()) == 2


def test_variable_substitution():
    """Test YAML variable substitution."""
    wf = Workflow('examples/gmail_sender.yaml', context={'email': 'user@test.com'})
    result = wf.substitute("Hello {{email}}")
    assert result == "Hello user@test.com"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
