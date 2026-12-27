"""Shared timeout handling for development test commands."""

import os
import signal
import subprocess
import sys


def stop_command(proc: subprocess.Popen) -> None:
    """Stop the shell, stop its children and drain their output after a timeout."""
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill.exe", "/T", "/F", "/PID", str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            proc.kill()
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        # A detached child can retain a pipe after the shell exits.
        proc.kill()
        proc.wait()
