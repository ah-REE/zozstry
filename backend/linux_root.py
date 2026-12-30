"""Run the engine as root on Linux and pass its progress back to the window.

Only root may write to a drive. pkexec shows the desktop's own password window.
Some setups, such as i3 or Sway without a polkit agent, have no such window.
There the engine opens a terminal and asks with sudo instead.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

# How each terminal starts a program.
TERMINALS = [
    ["xdg-terminal-exec"],
    ["x-terminal-emulator", "-e"],
    ["gnome-terminal", "--"],
    ["konsole", "-e"],
    ["xfce4-terminal", "-x"],
    ["alacritty", "-e"],
    ["kitty"],
    ["foot"],
    ["xterm", "-e"],
]

SECONDS_TO_TYPE_PASSWORD = 120
SECONDS_TO_START_TERMINAL = 5

# pkexec's own exit codes. Any other code comes from the engine.
DISMISSED = 126
COULD_NOT_ASK = 127

CANCELED = "Canceled. Zozstry needs your password to write to the drive. Nothing was changed."


def ways_to_become_root():
    ways = []
    if shutil.which("pkexec"):
        ways.append(["pkexec"])
    if shutil.which("sudo"):
        ways += [terminal + ["sudo"] for terminal in TERMINALS if shutil.which(terminal[0])]
    return ways


def engine_command(folder):
    """Return the command that starts this engine again."""
    if not getattr(sys, "frozen", False):
        return [sys.executable, os.path.abspath(sys.argv[0])]
    if os.environ.get("APPIMAGE"):
        # Root can't read files inside a running AppImage, so give it a copy.
        # Only this user can write to the folder, so nobody can swap the file.
        return [shutil.copy2(sys.executable, folder)]
    return [sys.executable]


def wait_for_engine(server, process, in_terminal):
    """Wait for the engine to connect. Returns the connection and how long it took to end.

    The connection is None if the password step ended without one.
    """
    started = time.monotonic()
    ended_after = None
    while True:
        # Look at the process first, so a connection made just before it ended still counts.
        if process.poll() is not None and ended_after is None:
            ended_after = time.monotonic() - started
        try:
            return server.accept()[0], ended_after
        except socket.timeout:
            pass
        if ended_after is None:
            continue
        # Some terminals return at once and keep running in the background.
        in_background = in_terminal and process.returncode == 0 and ended_after < SECONDS_TO_START_TERMINAL
        if not in_background or time.monotonic() - started > SECONDS_TO_TYPE_PASSWORD:
            return None, ended_after


def last_line(text):
    """The line that explains a crash. PyInstaller adds a general one after it."""
    lines = [line for line in text.splitlines() if line.strip()]
    useful = [line for line in lines if "Failed to execute script" not in line]
    return (useful or lines or ["no message"])[-1]


def run_as_root(arguments):
    """Start the engine as root and print every line it sends. Returns an exit code."""
    problem = "Zozstry couldn't ask for your password. Install polkit, which provides pkexec."

    with tempfile.TemporaryDirectory(prefix="zozstry-") as folder, \
            socket.create_server(("127.0.0.1", 0)) as server:
        server.settimeout(0.5)
        port = str(server.getsockname()[1])
        command = engine_command(folder) + ["--ipc", port] + arguments

        for way in ways_to_become_root():
            in_terminal = way != ["pkexec"]
            with tempfile.TemporaryFile() as errors:
                try:
                    process = subprocess.Popen(
                        way + command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errors
                    )
                except OSError:
                    continue

                connection, ended_after = wait_for_engine(server, process, in_terminal)
                if connection:
                    with connection, connection.makefile("r", encoding="utf-8") as lines:
                        for line in lines:
                            print(line.strip(), flush=True)
                    return 0

                errors.seek(0)
                said = errors.read().decode("utf-8", "replace").strip()

            # A terminal that was open for a while did ask. One that failed at once did not.
            terminal_asked = in_terminal and (process.returncode == 0 or ended_after > SECONDS_TO_START_TERMINAL)
            if process.returncode == DISMISSED or terminal_asked:
                problem = CANCELED
                break
            if "Not authorized" in said:
                problem = "The password was wrong, or your account can't use administrator rights. Nothing was changed."
                break
            if not in_terminal and process.returncode != COULD_NOT_ASK:
                problem = f"The engine couldn't start as administrator: {last_line(said)}"
                break
            # This way can't ask on this desktop. Try the next one.
            problem = (
                "Zozstry couldn't ask for your password. "
                f"Install a polkit authentication agent for your desktop.\n{last_line(said)}"
            )

    print(json.dumps({"error": problem}), flush=True)
    return 1
