"""Create a lab workspace: a git repo whose HEAD is the buggy notification starter."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixture"
AUTHOR_NAME = "Lab Author"
AUTHOR_EMAIL = "lab-author@example.invalid"

UNKEYED_SEND = "        self.sink.send(event.recipient, event.message)\n"
KEYED_SEND = "        self.sink.send(event.recipient, event.message, idempotency_key=event.event_id)\n"

CRASH_PARTS = [
    (
        'class SimulatedCrash(Exception):\n'
        '    """Raised by a Processor told to stop right after it sends."""\n\n\n',
        "",
    ),
    ("def __init__(self, sink, crash_after_send=False):", "def __init__(self, sink):"),
    ("        self.crash_after_send = crash_after_send\n", ""),
    (
        "        if self.crash_after_send:\n"
        "            raise SimulatedCrash(event.event_id)\n",
        "",
    ),
]

SEND_RETURNS = [
    ("                return False\n", "                return\n"),
    ("        return True\n", ""),
]

TEST_SEND_RETURNS = [
    (
        '        self.assertTrue(sink.send("ana", "hi", idempotency_key="k1"))\n'
        '        self.assertFalse(sink.send("ana", "hi", idempotency_key="k1"))\n',
        '        sink.send("ana", "hi", idempotency_key="k1")\n'
        '        sink.send("ana", "hi", idempotency_key="k1")\n',
    ),
]

COMMITS = [
    (
        "Add task notification processor",
        "Processor sends each TaskEvent through DeliverySink keyed by event_id,\n"
        "so the sink drops a repeat of the same event.",
    ),
    (
        "Add crash injection to Processor",
        "crash_after_send raises SimulatedCrash right after the send, before the\n"
        "event is recorded as completed, so retry paths can be exercised.",
    ),
    (
        "Pass idempotency key when Processor sends",
        "A Processor that crashed after sending never recorded the event as\n"
        "completed. The retry ran in a new Processor, and because the send call\n"
        "omitted idempotency_key the sink delivered the message a second time.\n"
        "Pass idempotency_key=event.event_id again.",
    ),
    (
        "Report from DeliverySink.send whether it delivered",
        "send returns True for a new delivery and False for a repeated key.",
    ),
]


class SetupError(Exception):
    pass


def replace_each(text, replacements, label):
    for old, new in replacements:
        count = text.count(old)
        if count != 1:
            raise SetupError(
                f"{label}: expected exactly one occurrence of {old!r}, found {count}; "
                "fixture/ no longer matches the history templates in setup.py"
            )
        text = text.replace(old, new)
    return text


def read_fixture(name):
    path = FIXTURE / name
    if not path.is_file():
        raise SetupError(f"missing fixture file {path}")
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def history():
    source = read_fixture("notifications.py")
    tests = read_fixture("test_notifications.py")

    fixed = replace_each(source, [(UNKEYED_SEND, KEYED_SEND)] + SEND_RETURNS, "commit 3")
    crash_added = replace_each(fixed, [(KEYED_SEND, UNKEYED_SEND)], "commit 2")
    initial = replace_each(crash_added, CRASH_PARTS + [(UNKEYED_SEND, KEYED_SEND)], "commit 1")
    early_tests = replace_each(tests, TEST_SEND_RETURNS, "tests before commit 4")

    gitignore = "__pycache__/\n"
    return [
        {".gitignore": gitignore, "notifications.py": initial, "test_notifications.py": early_tests},
        {"notifications.py": crash_added},
        {"notifications.py": fixed},
        {"notifications.py": source, "test_notifications.py": tests},
    ]


def git(repo, *args, env=None):
    result = subprocess.run(
        ["git", *args], cwd=repo, env=env, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise SetupError(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout


def prepare_target(target):
    if target.exists() and not target.is_dir():
        raise SetupError(f"{target} exists and is not a directory")
    if target.is_dir() and any(target.iterdir()):
        raise SetupError(f"{target} is not empty; choose a new or empty directory")
    target.mkdir(parents=True, exist_ok=True)


def build(target):
    if shutil.which("git") is None:
        raise SetupError("git is not on PATH")
    trees = history()
    prepare_target(target)

    git(target, "init", "--quiet")
    git(target, "symbolic-ref", "HEAD", "refs/heads/main")
    git(target, "config", "user.name", AUTHOR_NAME)
    git(target, "config", "user.email", AUTHOR_EMAIL)
    git(target, "config", "core.autocrlf", "false")
    git(target, "config", "commit.gpgsign", "false")

    for index, (tree, (subject, body)) in enumerate(zip(trees, COMMITS)):
        for name, text in tree.items():
            (target / name).write_text(text, encoding="utf-8", newline="\n")
        git(target, "add", "--all")
        stamp = f"2026-01-0{index + 1}T10:00:00+00:00"
        env = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        git(target, "commit", "--quiet", "-m", subject, "-m", body, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True, type=Path, help="new or empty directory")
    args = parser.parse_args()
    target = args.output.resolve()
    try:
        build(target)
    except SetupError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"lab workspace ready at {target}")
    print(git(target, "log", "--oneline").rstrip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
