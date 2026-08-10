"""
Native laptop notifications.

Used for the two moments the dashboard needs to reach the person
even when Focus Day isn't the focused window: "time to decide/
start something" and "that something is done". These are real OS
notification banners, not another in-app popup - the whole point
is that they show up once and go away on their own, instead of
piling up as extra windows the way the old evening-decision dialog
did.

Deliberately dependency-free: on macOS this shells out to
`osascript`, which ships with the OS, so there's nothing extra to
install. If a notification ever fails for any reason (unsupported
OS, `osascript` missing, etc.) it's swallowed - a missed notification
should never crash the dashboard.
"""

import platform
import subprocess


def _escape(text):
    return text.replace("\\", "\\\\").replace('"', '\\"')


def notify(title, message):

    system = platform.system()

    try:

        if system == "Darwin":

            script = (
                f'display notification "{_escape(message)}" '
                f'with title "{_escape(title)}"'
            )

            subprocess.run(
                ["osascript", "-e", script],
                check=False,
                capture_output=True,
            )

        elif system == "Windows":

            script = (
                "New-BurntToastNotification -Text "
                f'"{_escape(title)}", "{_escape(message)}"'
            )

            subprocess.run(
                ["powershell", "-Command", script],
                check=False,
                capture_output=True,
            )

        else:

            subprocess.run(
                [
                    "notify-send",
                    title,
                    message,
                ],
                check=False,
                capture_output=True,
            )

    except Exception:
        # A missed notification is not worth interrupting the
        # dashboard over.
        pass