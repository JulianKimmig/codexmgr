"""Load settings profiles and resolve the selected project's defaults."""

from collections.abc import Mapping, MutableMapping
from pathlib import Path
from typing import Any

from ..core.errors import CommandError
from ..core.toml_io import ensure_toml_table, load_optional_toml_file, plain_toml_value

DEFAULT_PROFILE = "default"


def load_settings_profiles(codexmgr_home: Path) -> dict[str, dict[str, Any]]:
    """Return validated profile definitions from the optional home manifest.

    Args:
        codexmgr_home: Directory containing the optional settings.toml file.

    Returns:
        Profile names and their plain TOML values.
    """
    path = codexmgr_home / "settings.toml"
    document = load_optional_toml_file(path)
    for key in document.keys() - {"profiles"}:
        raise CommandError(f"Unsupported settings manifest key '{key}': {path}")
    profiles = document.get("profiles", {})
    if not isinstance(profiles, Mapping):
        raise CommandError(f"[profiles] must be a table: {path}")
    for name, profile in profiles.items():
        if not name.strip() or not isinstance(profile, Mapping):
            raise CommandError(f"Settings profile '{name}' must be a named table: {path}")
        skills = profile.get("skills", {})
        if not isinstance(skills, Mapping) or "config" in skills:
            raise CommandError(
                f"Settings profile '{name}' cannot define skills.config or replace [skills]: {path}",
            )
        if "mcp_servers" in profile:
            raise CommandError(f"Settings profile '{name}' cannot define mcp_servers: {path}")
    return plain_toml_value(profiles)


def resolve_settings_profile(config: Mapping[str, Any], codexmgr_home: Path) -> dict[str, Any]:
    """Combine the default profile and the saved project selection.

    Args:
        config: Project codexmgr configuration holding the optional selection.
        codexmgr_home: Directory containing the available profiles.

    Returns:
        Default values with the selected profile layered over them.
    """
    name = settings_profile_name(config)
    profiles = load_settings_profiles(codexmgr_home)
    defaults = profiles.get(DEFAULT_PROFILE, {})
    if name == DEFAULT_PROFILE:
        return defaults
    if name not in profiles:
        raise CommandError(f"Settings profile '{name}' not found in {codexmgr_home / 'settings.toml'}")
    return _overlay(defaults, profiles[name])


def settings_profile_name(config: Mapping[str, Any]) -> str:
    """Return the project's selected profile name.

    Args:
        config: Project codexmgr configuration holding the optional selection.

    Returns:
        The explicit profile name or the automatic default.
    """
    settings = config.get("settings", {})
    if not isinstance(settings, Mapping):
        raise CommandError("codexmgr.toml [settings] must be a table")
    name = settings.get("profile", DEFAULT_PROFILE)
    if not isinstance(name, str) or not name.strip():
        raise CommandError("codexmgr.toml settings.profile must be a non-empty profile name")
    return name


def select_settings_profile(config: MutableMapping[str, Any], name: str) -> None:
    """Update the project selection in memory, clearing it for the default.

    Args:
        config: Mutable project codexmgr configuration.
        name: Requested profile name, or default to clear the selection.
    """
    if name == DEFAULT_PROFILE and "settings" not in config:
        return
    settings = ensure_toml_table(config, "settings", "codexmgr.toml [settings] must be a table")
    if name == DEFAULT_PROFILE:
        settings.pop("profile", None)
        if not settings:
            config.pop("settings")
    else:
        settings["profile"] = name


def _overlay(defaults: Mapping[str, Any], selected: Mapping[str, Any]) -> dict[str, Any]:
    """Overlay selected values recursively across tables, replacing other values.

    Args:
        defaults: Lower-priority settings at the current table level.
        selected: Higher-priority settings at the same level.

    Returns:
        A combined mapping that leaves both input profiles intact.
    """
    merged = dict(defaults)
    for key, value in selected.items():
        base = merged.get(key)
        merged[key] = _overlay(base, value) if isinstance(base, Mapping) and isinstance(value, Mapping) else value
    return merged
