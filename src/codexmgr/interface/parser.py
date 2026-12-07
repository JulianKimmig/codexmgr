"""Argument parser construction for the codexmgr CLI."""

import argparse

from ..commands.navigation import add_cd_arguments
from .parsers.agents import add_agents_parser
from .parsers.guides import add_guides_parser
from .parsers.mcp import add_mcp_parser
from .parsers.settings import add_settings_parser


def build_parser() -> argparse.ArgumentParser:
    """Build the codexmgr argument parser.

    Returns:
        Configured top-level argparse parser.
    """
    parser = argparse.ArgumentParser(prog="codexmgr")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("setup", help="Create a project .codex directory")
    _add_apply_parser(subparsers)
    _add_cd_parser(subparsers)
    _add_codex_parser(subparsers)
    _add_agentsmd_parser(subparsers)
    add_agents_parser(subparsers, _add_no_sync_argument)
    _add_skill_parser(subparsers)
    _add_hooks_parser(subparsers)
    _add_rules_parser(subparsers)
    add_guides_parser(subparsers)
    _add_package_parser(subparsers)
    add_mcp_parser(subparsers, _add_no_sync_argument)
    add_settings_parser(subparsers, _add_no_sync_argument)
    _add_tui_parser(subparsers)
    _add_init_template_parser(subparsers)
    subparsers.add_parser("doctor", help="Check project configuration health")
    subparsers.add_parser("status", help="Summarize project codexmgr state")
    return parser


def _add_apply_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add the apply parser.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    apply = subparsers.add_parser("apply", help="Apply the project configuration")
    apply.add_argument(
        "--check",
        action="store_true",
        help="Fail when generated files are out of sync without writing them",
    )
    apply.add_argument(
        "--diff",
        action="store_true",
        help="Print generated file diffs without writing them",
    )
    apply.add_argument(
        "--resolve",
        action="append",
        default=[],
        nargs=2,
        metavar=("TARGET", "ACTION"),
        help=(
            "Resolve a copy conflict or new local file with keep-local, "
            "overwrite-local, or update-source; repeat per target"
        ),
    )


def _add_cd_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add the cd parser.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    cd = subparsers.add_parser("cd", help="Launch shell in CODEXMGR_HOME")
    add_cd_arguments(cd)


def _add_codex_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add the codex pass-through parser.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    codex = subparsers.add_parser("codex", add_help=False, help="Run codex")
    codex.add_argument("codex_args", nargs=argparse.REMAINDER)


def _add_agentsmd_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add AGENTS.md snippet management parsers.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    agentsmd = subparsers.add_parser("agentsmd", help="Manage AGENTS.md fragments")
    agentsmd_subparsers = agentsmd.add_subparsers(
        dest="agentsmd_command",
        required=True,
    )

    add = agentsmd_subparsers.add_parser("add", help="Add an AGENTS.md template")
    _add_no_sync_argument(add)
    add.add_argument(
        "references",
        nargs="+",
        help="Template names or TOML file paths",
    )

    remove = agentsmd_subparsers.add_parser("remove", help="Remove a template")
    _add_no_sync_argument(remove)
    remove.add_argument("source_ids", nargs="+", help="Template source identifiers")

    agentsmd_subparsers.add_parser("list", help="List available templates")

    show = agentsmd_subparsers.add_parser("show", help="Render a template")
    show.add_argument("reference", help="Template name or TOML file path")

    validate = agentsmd_subparsers.add_parser("validate", help="Validate a template")
    validate.add_argument("reference", help="Template name or TOML file path")


def _add_skill_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add skill management parsers.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    skill = subparsers.add_parser("skill", help="Manage project skill configuration")
    skill_subparsers = skill.add_subparsers(dest="skill_command", required=True)

    enable = skill_subparsers.add_parser("enable", help="Enable skills or groups")
    _add_no_sync_argument(enable)
    enable.add_argument("skills", nargs="+", help="Skill names, paths, or groups ending in /")

    disable = skill_subparsers.add_parser("disable", help="Disable skills or groups")
    _add_no_sync_argument(disable)
    disable.add_argument("skills", nargs="+", help="Skill names, paths, or groups ending in /")

    skill_subparsers.add_parser("list", help="List available and configured skills")


def _add_hooks_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add hook bundle management parsers.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    hooks = subparsers.add_parser("hooks", help="Manage project hook configuration")
    hooks_subparsers = hooks.add_subparsers(dest="hooks_command", required=True)

    enable = hooks_subparsers.add_parser("enable", help="Enable a hook bundle")
    _add_no_sync_argument(enable)
    enable.add_argument("hooks", nargs="+", help="Hook bundle names")

    disable = hooks_subparsers.add_parser("disable", help="Disable a hook bundle")
    _add_no_sync_argument(disable)
    disable.add_argument("hooks", nargs="+", help="Hook bundle names")

    hooks_subparsers.add_parser("list", help="List available and configured hooks")


def _add_rules_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add reusable rule management parsers.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    rules = subparsers.add_parser("rules", help="Manage reusable rule files")
    rules_subparsers = rules.add_subparsers(dest="rules_command", required=True)

    enable = rules_subparsers.add_parser("enable", help="Enable rule files or folders")
    _add_no_sync_argument(enable)
    enable.add_argument("rules", nargs="+", help="Rule file or folder refs")

    disable = rules_subparsers.add_parser("disable", help="Disable rule files or folders")
    _add_no_sync_argument(disable)
    disable.add_argument("rules", nargs="+", help="Rule file or folder refs")

    rules_subparsers.add_parser("list", help="List available and configured rules")


def _add_package_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add packaged configuration management parsers.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    package = subparsers.add_parser("package", help="Manage packaged configurations")
    package_subparsers = package.add_subparsers(
        dest="package_command",
        required=True,
    )

    package_subparsers.add_parser("list", help="List available packages")

    enable = package_subparsers.add_parser("enable", help="Enable a package")
    _add_no_sync_argument(enable)
    _add_profiles_argument(enable)
    enable.add_argument("packages", nargs="+", help="Package names")

    disable = package_subparsers.add_parser("disable", help="Disable a package")
    _add_no_sync_argument(disable)
    _add_profiles_argument(disable)
    disable.add_argument("packages", nargs="+", help="Package names")


def _add_tui_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add the interactive TUI parser.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    tui = subparsers.add_parser("tui", help="Open the interactive project manager")
    _add_no_sync_argument(tui)
    tui.add_argument(
        "--show-diff",
        action="store_true",
        help="Show unified generated-file diffs in the dashboard",
    )


def _add_init_template_parser(subparsers: argparse._SubParsersAction) -> None:
    """Add starter template creation parsers.

    Args:
        subparsers: Top-level subparser action.

    Returns:
        None. The parser is mutated in place.
    """
    init = subparsers.add_parser("init-template", help="Create starter templates")
    init_subparsers = init.add_subparsers(dest="init_template_command", required=True)
    agentsmd = init_subparsers.add_parser("agentsmd", help="Create AGENTS.md snippet")
    agentsmd.add_argument("name", help="Bare template name")


def _add_no_sync_argument(parser: argparse.ArgumentParser) -> None:
    """Add the shared sync opt-out flag to a mutating command.

    Args:
        parser: Subcommand parser that updates .codex/codexmgr.toml.

    Returns:
        None. The parser is mutated in place.
    """
    parser.add_argument(
        "--no-sync",
        action="store_true",
        help="Do not run apply after updating codexmgr.toml",
    )


def _add_profiles_argument(parser: argparse.ArgumentParser) -> None:
    """Add package profile selection flags to a parser.

    Args:
        parser: Subcommand parser for package profile-aware mutations.

    Returns:
        None. The parser is mutated in place.
    """
    parser.add_argument(
        "--profile",
        dest="profiles",
        action="extend",
        nargs="+",
        default=[],
        help="Package profile names to merge into the package selection",
    )
