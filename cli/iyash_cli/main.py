"""Entry point — Phase 7."""
import click
from iyash_cli import auth, apps, versions, config_cmd

@click.group()
def cli():
    """iYash personal app store CLI."""

cli.add_command(auth.auth)
cli.add_command(apps.apps)
cli.add_command(versions.versions)
cli.add_command(config_cmd.config)
