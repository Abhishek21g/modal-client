# Copyright Modal Labs 2026
"""Process-group helpers for Sandbox.exec workloads that spawn subprocesses.

When ``Sandbox.exec(..., timeout=...)`` times out, only the direct process may
receive the kill signal; child processes can survive as orphans (modal-client#3992).
Wrapping shell commands in a dedicated process group (``setsid``) lets callers
reap the full tree on timeout.

Note: ``setsid`` is available in Modal sandboxes (Linux). It is not present on
macOS hosts, so local tests should skip when ``setsid`` is unavailable.
"""

from __future__ import annotations

import shlex
import uuid


def wrap_shell_command(command: str, *, marker: str | None = None) -> tuple[tuple[str, ...], str]:
    """Wrap a shell command so it runs in its own process group.

    Returns ``(exec_argv, pgid_file)``. On timeout, run ``kill_process_group_command(pgid_file)``
    in a follow-up ``Sandbox.exec`` to terminate descendants.

    Args:
        command: Shell command string executed under ``bash -lc``.
        marker: Optional identifier for the pgid file path (defaults to random hex).
    """
    marker = marker or uuid.uuid4().hex[:8]
    pgid_file = f"/tmp/.modal_exec_pgid_{marker}"
    escaped = command.replace("'", "'\"'\"'")
    wrapped = (
        f"setsid bash -lc '{escaped}' &\n"
        f"echo $! > {pgid_file}\n"
        f"wait $!\n"
        f"exit $?"
    )
    return ("bash", "-c", wrapped), pgid_file


def kill_process_group_command(pgid_file: str) -> tuple[str, ...]:
    """Argv for a follow-up exec that SIGTERM/SIGKILLs the wrapped process group."""
    quoted = shlex.quote(pgid_file)
    return (
        "bash",
        "-c",
        f"PGID=$(cat {quoted}); "
        "kill -TERM -- -$PGID 2>/dev/null; sleep 1; "
        "kill -KILL -- -$PGID 2>/dev/null; true",
    )
