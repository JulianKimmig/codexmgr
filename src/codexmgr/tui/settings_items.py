"""Display and stage one settings profile in the project TUI."""

from ..core.errors import CommandError
from ..settings.profiles import (
    DEFAULT_PROFILE,
    load_settings_profiles,
    resolve_settings_profile,
    select_settings_profile,
    settings_profile_name,
)
from .models import ManagedItem
from .state import StagedConfig


def settings_items(staged: StagedConfig) -> tuple[list[ManagedItem], str]:
    """List settings profiles and identify the project's staged selection.

    Args:
        staged: In-memory project configuration and settings manifest location.

    Returns:
        Display rows and a warning when the profiles or selection are invalid.
    """
    try:
        current = settings_profile_name(staged.config)
        profiles = load_settings_profiles(staged.codexmgr_home)
    except CommandError as exc:
        return [], str(exc)
    available = {*profiles, DEFAULT_PROFILE}
    names = [DEFAULT_PROFILE, *sorted((available | {current}) - {DEFAULT_PROFILE})]
    return [
        ManagedItem(name, "enabled" if name == current else "available", missing=name not in available)
        for name in names
    ], ""


def stage_settings_profile(staged: StagedConfig, name: str) -> None:
    """Validate and stage the requested settings profile without saving.

    Args:
        staged: In-memory project configuration to update.
        name: Profile to activate, or default to clear the named selection.
    """
    resolve_settings_profile({"settings": {"profile": name}}, staged.codexmgr_home)
    select_settings_profile(staged.config, name)
