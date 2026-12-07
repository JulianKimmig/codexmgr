"""List settings profiles and persist a project's profile selection."""

import argparse
from pathlib import Path
from typing import TextIO

from ..core.paths import config_path
from ..core.toml_io import write_toml_file
from ..project.apply import execute_prepared_project_apply, prepare_project_state_apply
from ..project.build import build_project_state_from_config
from ..project.config import load_required_project_config
from .profiles import load_settings_profiles, resolve_settings_profile, select_settings_profile


def run_settings_command(
    args: argparse.Namespace, cwd: Path, codex_home: Path, codexmgr_home: Path, stdout: TextIO,
) -> int:
    """Run the parsed settings command.

    Args:
        args: The parsed settings subcommand and its arguments.
        cwd: Current project directory when making a selection.
        codex_home: Codex home used during project apply.
        codexmgr_home: Shared settings profile directory.
        stdout: Output stream for results.

    Returns:
        Zero after listing profiles or saving the selection.
    """
    if args.settings_command == "list":
        for name in sorted(load_settings_profiles(codexmgr_home)):
            stdout.write(f"{name}\n")
        return 0

    config = load_required_project_config(cwd)
    select_settings_profile(config, args.profile)
    if args.no_sync:
        resolve_settings_profile(config, codexmgr_home)
    else:
        state = build_project_state_from_config(config, cwd, codex_home, codexmgr_home)
        prepared = prepare_project_state_apply(state, cwd=cwd)
        execute_prepared_project_apply(prepared)
    write_toml_file(config_path(cwd), config)
    stdout.write(f"Selected settings profile: {args.profile}\n")
    return 0
