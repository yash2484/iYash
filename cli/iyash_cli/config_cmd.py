"""Config commands (set server URL, show config) — Phase 7."""
import click

@click.group(name="config")
def config():
    """CLI configuration commands."""
