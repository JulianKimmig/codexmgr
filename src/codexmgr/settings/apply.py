"""Reconcile settings defaults with a comment-preserving Codex document."""

from collections.abc import Mapping, MutableMapping
from typing import Any

from ..core.toml_io import new_toml_table, plain_toml_value

_MISSING = object()


def apply_settings_defaults(
    codex_config: MutableMapping[str, Any],
    defaults: Mapping[str, Any],
    previous_lock: Mapping[str, Any],
) -> dict[str, Any]:
    """Fill missing settings and refresh values still owned by codexmgr.

    Args:
        codex_config: Mutable project Codex document, including manual settings.
        defaults: Effective defaults for the selected settings profile.
        previous_lock: Previous project lock with recorded values and table paths.

    Returns:
        New lock section or an empty mapping when no settings are owned.
    """
    previous = plain_toml_value(previous_lock.get("settings", {}))
    if not isinstance(previous, dict):
        previous = {}
    previous_values = previous.get("generated", {})
    if not isinstance(previous_values, dict):
        previous_values = {}
    previous_tables = previous.get("created_tables", [])
    created = {
        tuple(path) for path in previous_tables
        if isinstance(path, list) and all(isinstance(part, str) for part in path)
    } if isinstance(previous_tables, list) else set()
    reconciler = _SettingsReconciler(created)
    generated = reconciler.reconcile(codex_config, defaults, previous_values, ())
    if not generated:
        return {}
    return {
        "generated": generated,
        "created_tables": [list(path) for path in sorted(reconciler.created)],
    }


class _SettingsReconciler:
    """Merge defaults into a TOML document while tracking generated tables."""

    def __init__(self, previous_tables: set[tuple[str, ...]]) -> None:
        """Initialize tracking for the current apply.

        Args:
            previous_tables: Paths of tables codexmgr created during the prior apply.
        """
        self.previous_tables = previous_tables
        self.created: set[tuple[str, ...]] = set()

    def reconcile(
        self,
        target: MutableMapping[str, Any],
        defaults: Mapping[str, Any],
        previous: Mapping[str, Any],
        prefix: tuple[str, ...],
    ) -> dict[str, Any]:
        """Update one table and return settings still owned within it.

        Args:
            target: The existing TOML table, or a new table for missing keys.
            defaults: Current profile values at this level.
            previous: Previously generated values at this level.
            prefix: Path segments for the table being updated.

        Returns:
            Only the settings generated for this table and its descendants.
        """
        generated = {}
        for key in dict.fromkeys((*defaults, *previous)):
            path = (*prefix, key)
            value = self._reconcile_key(target, path, defaults.get(key, _MISSING), previous.get(key, _MISSING))
            if value is not _MISSING:
                generated[key] = value
        return generated

    def _reconcile_key(
        self,
        target: MutableMapping[str, Any],
        path: tuple[str, ...],
        default: Any,
        previous: Any,
    ) -> Any:
        """Update one key in the target table.

        Args:
            target: The mutable parent table in the Codex document.
            path: The full path to the setting relative to the document root.
            default: The desired profile value or the missing marker.
            previous: The recorded generated value or the missing marker.

        Returns:
            The generated value or the missing marker when codexmgr does not own it.
        """
        key = path[-1]
        current = target.get(key, _MISSING)
        if isinstance(current, MutableMapping):
            generated = self.reconcile(current, _table_values(default), _table_values(previous), path)
            if generated:
                if path in self.previous_tables:
                    self.created.add(path)
                return generated
            if current or path not in self.previous_tables:
                return _MISSING
            del target[key]
            current = _MISSING

        if current is not _MISSING and not _same_value(plain_toml_value(current), previous):
            return _MISSING
        if isinstance(default, Mapping):
            table = new_toml_table()
            generated = self.reconcile(table, default, {}, path)
            if generated:
                target[key] = table
                self.created.add(path)
                return generated
            default = _MISSING
        if default is _MISSING:
            if current is not _MISSING:
                del target[key]
            return _MISSING
        if not _same_value(plain_toml_value(current), default):
            target[key] = default
        return default


def _table_values(value: Any) -> Mapping[str, Any]:
    """Return the settings descendants for a TOML value or the missing marker.

    A table value supplies its children. Other inputs return an empty mapping.
    """
    return value if isinstance(value, Mapping) else {}


def _same_value(current: Any, expected: Any) -> bool:
    """Compare a current and expected plain TOML value or missing marker.

    Return True when both values and their types match throughout containers.
    """
    if type(current) is not type(expected):
        return False
    if isinstance(current, list):
        return len(current) == len(expected) and all(_same_value(a, b) for a, b in zip(current, expected))
    if isinstance(current, dict):
        return current.keys() == expected.keys() and all(
            _same_value(value, expected[key]) for key, value in current.items()
        )
    return current == expected
