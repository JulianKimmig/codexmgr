"""Argument parser for reusable Codex settings profiles."""

import argparse
from collections.abc import Callable


def add_settings_parser(
    subparsers: argparse._SubParsersAction,
    add_no_sync: Callable[[argparse.ArgumentParser], None],
) -> None:
    """Register profile listing and selection on the top-level CLI parser.

    Args:
        subparsers: Top-level subparser action.
        add_no_sync: Callback for the shared deferred-apply option.
    """
    settings = subparsers.add_parser("settings", help="Manage Codex settings profiles")
    commands = settings.add_subparsers(dest="settings_command", required=True)
    commands.add_parser("list", help="List available settings profiles")
    use = commands.add_parser("use", help="Select a settings profile for this project")
    use.add_argument("profile", help="Profile name, or default to clear the selection")
    add_no_sync(use)
