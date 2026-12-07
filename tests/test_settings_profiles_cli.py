"""Exercise reusable settings through the project CLI."""

from subprocess import CompletedProcess

import pytest

from codexmgr.tui.state import load_staged_config, save_staged_config


DEFAULTS = '''\
[profiles.default]
sandbox_mode = "workspace-write"
approval_policy = "on-request"
approvals_reviewer = "auto_review"

[profiles.manual-review]
approvals_reviewer = "user"
model = "manual-model"
'''


@pytest.fixture
def settings_project(workspace, run_cli_with_homes):
    """Provide independent homes, a settings manifest, and an initialized CLI."""
    project, codex_home = workspace
    manager = codex_home.parent / "manager-home"
    manager.mkdir()
    manifest = manager / "settings.toml"

    def cli(*args):
        """Run CLI arguments with the isolated project and homes."""
        return run_cli_with_homes(list(args), project, codex_home, manager)

    assert cli("setup")[0] == 0
    return project, manifest, cli


def test_default_and_named_profiles(settings_project, read_codex_config, read_project_config):
    """Implicit defaults apply, named selection persists, and default resets it."""
    project, manifest, cli = settings_project
    manifest.write_text(DEFAULTS, encoding="utf-8")
    assert cli("settings", "list") == (0, "default\nmanual-review\n", "")
    assert cli("apply")[0] == 0
    assert read_codex_config(project) == {
        "sandbox_mode": "workspace-write",
        "approval_policy": "on-request",
        "approvals_reviewer": "auto_review",
    }

    assert cli("settings", "use", "manual-review")[0] == 0
    assert read_project_config(project)["settings"]["profile"] == "manual-review"
    assert read_codex_config(project)["approvals_reviewer"] == "user"
    assert read_codex_config(project)["approval_policy"] == "on-request"

    manifest.write_text(DEFAULTS.replace("manual-model", "new-model"), encoding="utf-8")
    assert cli("apply")[0] == 0
    assert read_codex_config(project)["model"] == "new-model"
    assert cli("settings", "use", "default")[0] == 0
    assert "settings" not in read_project_config(project)
    assert read_codex_config(project)["approvals_reviewer"] == "auto_review"
    assert "model" not in read_codex_config(project)


def test_deferred_selection_and_sync_checks(settings_project, read_codex_config, read_project_config):
    """Staging and read-only checks leave generated outputs untouched until apply."""
    project, manifest, cli = settings_project
    manifest.write_text(DEFAULTS, encoding="utf-8")
    config = project / ".codex" / "config.toml"
    lock = project / ".codex" / "codexmgr.lock"
    config_before = config.read_bytes()
    assert cli("settings", "use", "manual-review", "--no-sync")[0] == 0
    assert read_project_config(project)["settings"]["profile"] == "manual-review"
    code, stdout, _ = cli("apply", "--check")
    assert code == 1 and "Out of sync: .codex/config.toml" in stdout
    code, stdout, _ = cli("apply", "--diff")
    assert code == 1 and '+approvals_reviewer = "user"' in stdout
    assert config.read_bytes() == config_before
    assert not lock.exists()
    assert cli("apply")[0] == 0
    assert read_codex_config(project)["approvals_reviewer"] == "user"
    snapshot = (config.read_bytes(), lock.read_bytes())
    assert cli("apply")[0] == 0
    assert cli("apply", "--check")[0] == 0
    assert snapshot == (config.read_bytes(), lock.read_bytes())


def test_nested_overrides_and_ownership(settings_project, read_codex_config):
    """Preserve manual values and formatting while withdrawing owned defaults."""
    project, manifest, cli = settings_project
    config = project / ".codex" / "config.toml"
    manual = 'sandbox_mode  =  "read-only" # project choice\n\n[features]\nmanual = true\n'
    config.write_text(manual, encoding="utf-8")
    manifest.write_text(DEFAULTS + '''
[profiles.default.features]
manual = false
shared = true

[profiles.manual-review.features]
shared = false

[profiles.manual-review.shell_environment_policy]
include_only = ["PATH"]
''', encoding="utf-8")
    assert cli("settings", "use", "manual-review")[0] == 0
    parsed = read_codex_config(project)
    assert parsed["sandbox_mode"] == "read-only"
    assert parsed["features"] == {"manual": True, "shared": False}
    assert parsed["shell_environment_policy"]["include_only"] == ["PATH"]
    edited = config.read_text(encoding="utf-8").replace('model = "manual-model"', 'model = "my-model" # customized')
    config.write_text(edited, encoding="utf-8")
    assert cli("settings", "use", "default")[0] == 0
    assert read_codex_config(project)["model"] == "my-model"
    assert read_codex_config(project)["features"]["shared"] is True
    assert "shell_environment_policy" not in read_codex_config(project)
    manifest.write_text("[profiles.default]\n", encoding="utf-8")
    assert cli("apply")[0] == 0
    parsed = read_codex_config(project)
    assert parsed == {"sandbox_mode": "read-only", "model": "my-model", "features": {"manual": True}}
    assert manual.splitlines()[0] in config.read_text(encoding="utf-8")
    assert '# customized' in config.read_text(encoding="utf-8")


def test_arrays_replace_and_generated_values_can_change_shape(settings_project, read_codex_config):
    """Use whole arrays and reconcile an owned scalar with a later table."""
    project, manifest, cli = settings_project
    manifest.write_text('''
[profiles.default]
approval_policy = "on-request"
[profiles.default.shell_environment_policy]
include_only = ["PATH", "USER"]
[profiles.manual-review.approval_policy.granular]
sandbox_approval = true
[profiles.manual-review.shell_environment_policy]
include_only = ["LANG"]
''', encoding="utf-8")
    assert cli("apply")[0] == 0
    assert read_codex_config(project)["approval_policy"] == "on-request"
    assert cli("settings", "use", "manual-review")[0] == 0
    parsed = read_codex_config(project)
    assert parsed["approval_policy"] == {"granular": {"sandbox_approval": True}}
    assert parsed["shell_environment_policy"]["include_only"] == ["LANG"]
    assert cli("apply", "--check")[0] == 0
    assert cli("settings", "use", "default")[0] == 0
    parsed = read_codex_config(project)
    assert parsed["approval_policy"] == "on-request"
    assert parsed["shell_environment_policy"]["include_only"] == ["PATH", "USER"]


@pytest.mark.parametrize("command", [("apply",), ("settings", "use", "manual-review", "--no-sync")])
def test_invalid_manifest_is_rejected_before_writes(settings_project, command):
    """Malformed input fails using its source path and leaves project files intact."""
    project, manifest, cli = settings_project
    manifest.write_text("[profiles.bad\n", encoding="utf-8")
    codex = project / ".codex"
    before = {path.name: path.read_bytes() for path in codex.iterdir()}
    code, _, stderr = cli(*command)
    assert code == 1 and str(manifest) in stderr
    assert before == {path.name: path.read_bytes() for path in codex.iterdir()}


def test_unknown_selection_and_removed_named_profile(settings_project, read_project_config):
    """An invalid selection leaves the prior choice and generated config intact."""
    project, manifest, cli = settings_project
    manifest.write_text(DEFAULTS, encoding="utf-8")
    assert cli("settings", "use", "manual-review")[0] == 0
    generated = project / ".codex" / "config.toml"
    before = generated.read_bytes()
    code, _, stderr = cli("settings", "use", "unknown")
    assert code == 1 and "unknown" in stderr
    assert read_project_config(project)["settings"]["profile"] == "manual-review"
    manifest.write_text("[profiles.default]\n", encoding="utf-8")
    code, _, stderr = cli("apply")
    assert code == 1 and "manual-review" in stderr
    assert generated.read_bytes() == before
    assert cli("settings", "use", "default")[0] == 0


@pytest.mark.parametrize("section", ["skills.config", "mcp_servers.sample"])
def test_profile_cannot_set_managed_sections(settings_project, section):
    """Reject ownership conflicts with the skill and MCP generators."""
    _, manifest, cli = settings_project
    manifest.write_text(f"[profiles.default.{section}]\nenabled = true\n", encoding="utf-8")
    code, _, stderr = cli("apply")
    assert code == 1 and section.split(".")[0] in stderr


def test_managed_launch_applies_defaults(settings_project, monkeypatch, read_codex_config):
    """The external Codex process is started after profile settings are written."""
    project, manifest, cli = settings_project
    manifest.write_text(DEFAULTS, encoding="utf-8")
    monkeypatch.setenv("CODEX_GLOBAL_AUTH", str(project / "nonexistent-auth.json"))
    calls = []

    def launch(argv, *, cwd, env):
        """Capture the external launch and read its project settings."""
        assert env["CODEX_HOME"] == str(project / ".codex" / ".runtime")
        calls.append((argv, cwd, read_codex_config(cwd)))
        return CompletedProcess(argv, 0)

    monkeypatch.setattr("codexmgr.commands.codex.subprocess.run", launch)
    assert cli("codex", "exec", "hello")[0] == 0
    assert calls == [(["codex", "exec", "hello"], project, {
        "sandbox_mode": "workspace-write", "approval_policy": "on-request", "approvals_reviewer": "auto_review",
    })]


def test_tui_save_applies_profile(settings_project, read_codex_config):
    """TUI save applies a staged project profile through the shared build."""
    project, manifest, cli = settings_project
    manifest.write_text(DEFAULTS, encoding="utf-8")
    assert cli("settings", "use", "manual-review", "--no-sync")[0] == 0
    staged = load_staged_config(project, manifest.parent.parent / "codex-home", manifest.parent)
    save_staged_config(staged, no_sync=False)
    assert read_codex_config(project)["approvals_reviewer"] == "user"
