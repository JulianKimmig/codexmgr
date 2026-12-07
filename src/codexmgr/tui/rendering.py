"""Rendering constants and helpers for the Textual TUI."""

from textual.binding import Binding
from rich.text import Text
from textual.widgets.selection_list import Selection

from .models import ManagedItem

APP_CSS = """
Screen {
    background: #101418;
    color: #d8dee9;
}
#layout {
    height: 1fr;
}
#nav {
    width: 26;
    padding: 1;
    border: solid #3a4658;
}
#main {
    width: 1fr;
    padding: 1;
}
#title {
    height: 3;
    text-style: bold;
}
#items {
    height: 1fr;
    border: solid #3a4658;
    padding: 1;
}
#rule-tree, #skill-tree, #guide-tree {
    height: 1fr;
    border: solid #3a4658;
    padding: 1;
}
#detail {
    height: 10;
    border: solid #3a4658;
    padding: 1;
}
#detail.settings-detail {
    height: 6;
}
#status {
    height: 3;
    color: #aeb8c4;
}
"""

SECTION_TITLES = {
    "dashboard": "Dashboard",
    "agentsmd": "AGENTS.md Templates",
    "skills": "Skills",
    "hooks": "Hooks",
    "agents": "Agents",
    "rules": "Rules",
    "packages": "Packages",
    "mcp": "MCP Servers",
    "guides": "Guides",
    "settings": "Settings Profiles",
}

NAV_LABELS = [
    "1 Dashboard",
    "2 AGENTS.md",
    "3 Skills",
    "4 Hooks",
    "5 Agents",
    "6 Rules",
    "7 Packages",
    "8 MCP",
    "9 Guides",
    "0 Settings Profiles",
    "",
    "space Cycle",
    "enter Open/close folder",
    "s Save",
    "r Refresh",
    "q Quit",
]

TUI_BINDINGS = [
    Binding("space", "cycle_state", "Cycle", priority=True),
    ("1", "section('dashboard')", "Dashboard"),
    ("2", "section('agentsmd')", "AGENTS.md"),
    ("3", "section('skills')", "Skills"),
    ("4", "section('hooks')", "Hooks"),
    ("5", "section('agents')", "Agents"),
    ("6", "section('rules')", "Rules"),
    ("7", "section('packages')", "Packages"),
    ("8", "section('mcp')", "MCP"),
    ("9", "section('guides')", "Guides"),
    ("0", "section('settings')", "Settings Profiles"),
    ("r", "refresh", "Refresh"),
    ("s", "save", "Save"),
    ("q", "quit", "Quit"),
]

STATE_STYLES = {
    "enabled": "bold green",
    "disabled": "yellow",
    "available": "dim",
    "partial": "cyan",
    "mixed": "cyan",
    "configured": "blue",
    "error": "bold red",
}


def selection_for_item(item: ManagedItem) -> Selection[str]:
    """Convert a display item into a Textual selection.

    Args:
        item: Display item.

    Returns:
        Textual selection object.
    """
    label = Text(item.name)
    label.append("  ")
    label.append(item.state, style=STATE_STYLES.get(item.state, "white"))
    if item.missing:
        label.append("  missing", style="bold red")
    if item.detail:
        label.append(f"  {item.detail}", style="dim")
    return Selection(label, item.selection_value(), item.state == "enabled")
