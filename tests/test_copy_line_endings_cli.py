"""CLI coverage for line endings in source-backed project copies."""

from collections.abc import Callable
from pathlib import Path

import pytest


@pytest.fixture
def managed_copy(
    workspace: tuple[Path, Path], run_cli_with_homes: Callable,
) -> tuple[Callable[..., tuple[int, str, str]], Path, Path]:
    """Set up a skill with a support file and return its CLI and paired paths."""
    project, codex_home = workspace
    manager_home = codex_home.parent / "manager-home"
    skill_dir = manager_home / "skills" / "review"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_bytes(b"---\nname: review\ndescription: Review.\n---\n")
    source = skill_dir / "support.dat"
    source.write_bytes(b"Initial content\n")
    target = project / ".agents" / "skills" / "review" / source.name

    def cli(*args: str) -> tuple[int, str, str]:
        """Run the given CLI arguments against the isolated project and homes."""
        return run_cli_with_homes(list(args), project, codex_home, manager_home)

    assert cli("setup")[0] == 0
    assert cli("skill", "enable", "review")[0] == 0
    assert target.is_file()
    return cli, source, target


@pytest.mark.parametrize("args", [("apply",), ("apply", "--check"), ("apply", "--diff"), ("status",), ("doctor",)])
@pytest.mark.parametrize("source_ending,target_ending", [(b"\n", b"\r\n"), (b"\r\n", b"\n")])
def test_line_ending_only_difference_is_in_sync(managed_copy, args, source_ending, target_ending):
    """Both directions of a line-ending-only change pass apply and sync checks."""
    cli, source, target = managed_copy
    lines = ("Café".encode(), b"second line", b"")
    source.write_bytes(source_ending.join(lines))
    target.write_bytes(target_ending.join(lines))

    code, stdout, stderr = cli(*args)

    assert code == 0, (stdout, stderr)
    assert stderr == ""
    assert "Out of sync" not in stdout
    assert "Warning: updating shared source" not in stdout
    if args == ("status",):
        assert "Generated files: in sync" in stdout


@pytest.mark.parametrize(
    "source_content,target_content",
    [
        (b"line\n", b"changed\r\n"),
        (b"line\n", b"line \r\n"),
        (b"line\n", b"line"),
        (b"\xff\n", b"\xff\r\n"),
        (b"a\x00b\n", b"a\x00b\r\n"),
    ],
    ids=["edited-text", "trailing-space", "missing-final-newline", "non-utf8", "null-byte"],
)
def test_content_differences_still_require_a_resolution(managed_copy, source_content, target_content):
    """Real text and binary changes still report drift and block unresolved apply."""
    cli, source, target = managed_copy
    source.write_bytes(source_content)
    target.write_bytes(target_content)

    code, stdout, stderr = cli("apply", "--check")
    assert code == 1
    assert "Out of sync: .agents/skills/review/support.dat" in stdout
    assert stderr == ""

    code, _, stderr = cli("apply")
    assert code == 1
    assert "Managed copy conflict: .agents/skills/review/support.dat" in stderr
    assert target.read_bytes() == target_content
    assert source.read_bytes() == source_content
