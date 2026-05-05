"""Auth commands (login, logout, whoami) — Phase 7."""
import click

@click.group()
def auth():
    """Authentication commands."""
