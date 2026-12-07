"""Exercise settings profile selection through the Textual project UI."""

import pytest
from textual.widgets import SelectionList, Static

from codexmgr.tui.app import CodexMgrTui


@pytest.fixture
def profile_project(workspace, run_cli_with_homes):
    """Set up a project with an automatic default and a named profile."""
    project, codex_home = workspace
    manager = codex_home.parent / "manager-home"
    manager.mkdir()
    manifest = manager / "settings.toml"
    manifest.write_text(
        '[profiles.default]\napprovals_reviewer = "auto_review"\n'
        '[profiles.manual-review]\napprovals_reviewer = "user"\n',
        encoding="utf-8",
    )

    def cli(*args):
        """Run CLI arguments with the isolated project and homes."""
        return run_cli_with_homes(list(args), project, codex_home, manager)

    assert cli("setup")[0] == 0
    return project, codex_home, manager, cli


@pytest.mark.asyncio
@pytest.mark.parametrize("no_sync", [False, True])
async def test_tui_selects_and_saves_one_profile(profile_project, read_project_config, read_codex_config, no_sync):
    """Space stages one profile and Save honors normal or deferred apply."""
    project, codex_home, manager, cli = profile_project
    app = CodexMgrTui(cwd=project, codex_home=codex_home, codexmgr_home=manager, no_sync=no_sync, show_diff=True)

    async with app.run_test() as pilot:
        await pilot.press("0")
        assert "Settings Profiles" in str(app.query_one("#title", Static).render())
        profiles = app.query_one("#items", SelectionList)
        assert profiles.selected == ["default"]
        await pilot.press("down", "space")
        assert profiles.selected == ["manual-review"]
        assert app.staged.dirty()
        assert "settings" not in read_project_config(project)
        assert read_codex_config(project)["approvals_reviewer"] == "auto_review"
        await pilot.press("1")
        assert "+++ .codex/config.toml" in str(app.query_one("#detail", Static).render())
        await pilot.press("0")
        assert profiles.selected == ["manual-review"]
        await pilot.press("s")
        assert profiles.selected == ["manual-review"]

    assert read_project_config(project)["settings"]["profile"] == "manual-review"
    assert read_codex_config(project)["approvals_reviewer"] == ("auto_review" if no_sync else "user")
    if no_sync:
        assert cli("apply")[0] == 0
        assert read_codex_config(project)["approvals_reviewer"] == "user"


@pytest.mark.asyncio
async def test_tui_click_keeps_exactly_one_profile_selected(profile_project):
    """Clicking a profile changes the selection and clicking it again keeps it active."""
    project, codex_home, manager, _ = profile_project
    app = CodexMgrTui(cwd=project, codex_home=codex_home, codexmgr_home=manager, no_sync=False, show_diff=False)

    async with app.run_test() as pilot:
        await pilot.press("0")
        profiles = app.query_one("#items", SelectionList)
        assert profiles.scrollable_content_region.height >= 2
        await pilot.click("#items", offset=(2, 3))
        assert profiles.selected == ["manual-review"]
        await pilot.click("#items", offset=(2, 3))
        assert profiles.selected == ["manual-review"]
        await pilot.press("r")
        assert profiles.selected == ["default"]


@pytest.mark.asyncio
async def test_tui_can_reset_a_missing_profile(profile_project, read_project_config, read_codex_config):
    """A project can return to automatic defaults after a profile disappears."""
    project, codex_home, manager, cli = profile_project
    assert cli("settings", "use", "manual-review")[0] == 0
    (manager / "settings.toml").unlink()
    app = CodexMgrTui(cwd=project, codex_home=codex_home, codexmgr_home=manager, no_sync=False, show_diff=False)

    async with app.run_test() as pilot:
        await pilot.press("0")
        profiles = app.query_one("#items", SelectionList)
        assert profiles.selected == ["manual-review"]
        assert "missing manual-review" in str(app.query_one("#detail", Static).render())
        await pilot.press("space", "s")
        assert profiles.selected == ["default"]

    assert "settings" not in read_project_config(project)
    assert "approvals_reviewer" not in read_codex_config(project)


@pytest.mark.asyncio
async def test_tui_reports_a_malformed_profile_manifest(profile_project):
    """Invalid settings appear in the section without preventing navigation."""
    project, codex_home, manager, _ = profile_project
    (manager / "settings.toml").write_text("[profiles.default\n", encoding="utf-8")
    app = CodexMgrTui(cwd=project, codex_home=codex_home, codexmgr_home=manager, no_sync=False, show_diff=False)

    async with app.run_test() as pilot:
        await pilot.press("0")
        assert "Settings Profiles" in str(app.query_one("#title", Static).render())
        assert "Invalid TOML" in str(app.query_one("#detail", Static).render())
        await pilot.press("1")
        assert "Dashboard" in str(app.query_one("#title", Static).render())
