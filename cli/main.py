#!/usr/bin/env python3
"""
Command-line interface for browser-bot framework.
Usage:
  browser-bot run <config> [--context KEY=VAL ...]
  browser-bot list
  browser-bot shell
"""

import os
import sys
import time
import click
from pathlib import Path
from typing import Dict

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.workflow import Workflow, load_workflow
from utils.logger import get_logger

logger = get_logger(__name__)


@click.group()
def cli():
    """Browser Bot Framework CLI."""
    pass


@cli.command()
@click.argument('config', type=click.Path(exists=True))
@click.option('--context', multiple=True, help='Context variables as KEY=VALUE')
@click.option('--headless/--no-headless', default=None, help='Override headless mode')
@click.option('--approve/--no-approve', default=None, help='Require approval for steps')
def run(config, context, headless, approve):
    """Run a workflow from YAML config."""
    # Parse context into dict
    ctx_dict = {}
    for item in context:
        if '=' not in item:
            click.echo(f"Invalid context: {item}. Use KEY=VALUE")
            sys.exit(1)
        key, val = item.split('=', 1)
        ctx_dict[key.strip()] = val.strip()

    # Load workflow
    workflow = load_workflow(config, context=ctx_dict)

    # Override config options if CLI flags provided
    if headless is not None:
        workflow.config['headless'] = headless
    if approve is not None:
        workflow.approval_required = approve

    # Run
    try:
        result = workflow.run()
        success = result['success']
        click.echo(click.style(f"\nWorkflow completed: {'SUCCESS' if success else 'FAILED'}", fg='green' if success else 'red'))
        click.echo(f"Steps: {len(result['results'])}")
        for r in result['results']:
            status = '✓' if r['success'] else '✗'
            color = 'green' if r['success'] else 'red'
            click.echo(click.style(f"  {status} Step {r['step']}: {r['action']}", fg=color))
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        click.echo("\nInterrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.exception("Workflow failed with error")
        click.echo(click.style(f"ERROR: {e}", fg='red'))
        sys.exit(1)


@cli.command()
@click.argument('site_dir', type=click.Path(exists=True), default='sites')
def list(site_dir):
    """List available site configurations."""
    sites_path = Path(site_dir)
    if not sites_path.exists():
        click.echo("Sites directory not found")
        return
    configs = list(sites_path.glob('**/config.yaml'))
    click.echo("Available site configurations:")
    for cfg in configs:
        rel = cfg.parent.relative_to(sites_path)
        click.echo(f"  - {rel}")
        # Show first line description if available
        try:
            with open(cfg) as f:
                import yaml
                data = yaml.safe_load(f)
                desc = data.get('description', 'No description')
                click.echo(f"      {desc}")
        except Exception:
            pass


@cli.command()
def shell():
    """Start interactive shell for testing (IPython if available)."""
    try:
        from IPython import embed
        embed()
    except ImportError:
        click.echo("IPython not installed. Run: pip install ipython")
        sys.exit(1)


if __name__ == '__main__':
    cli()
