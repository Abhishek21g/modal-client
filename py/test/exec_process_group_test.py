# Copyright Modal Labs 2026

from modal._utils.exec_process_group import kill_process_group_command, wrap_shell_command


def test_wrap_shell_command_includes_setsid_and_pgid_file():
    argv, pgid_file = wrap_shell_command("echo hello", marker="abc123")
    assert argv[0] == "bash"
    assert "setsid bash -lc 'echo hello'" in argv[2]
    assert pgid_file == "/tmp/.modal_exec_pgid_abc123"
    assert f"echo $! > {pgid_file}" in argv[2]


def test_wrap_shell_command_escapes_single_quotes():
    argv, _ = wrap_shell_command("echo it's fine", marker="x")
    assert "it'\"'\"'s fine" in argv[2]


def test_kill_process_group_command_targets_pgid_file():
    cmd = kill_process_group_command("/tmp/.modal_exec_pgid_test")
    assert cmd[0] == "bash"
    assert "kill -TERM -- -$PGID" in cmd[2]
    assert "kill -KILL -- -$PGID" in cmd[2]
    assert "/tmp/.modal_exec_pgid_test" in cmd[2]
