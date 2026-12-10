#!/usr/bin/env python3
"""Tests for the discord-report reporting loop wrapper.

Covers: subcommand level mapping (start/milestone -> info, finish ->
success), --title/--level/--stdin passthrough, notify-script resolution
order (DISCORD_NOTIFY_BIN > fleet adjacency > PATH), fail-closed exit 2
when no notify script resolves, and the no-send status subcommand.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/discord-reporting/scripts/discord-report"

STUB_SH = """#!/usr/bin/env sh
IFS="$(printf '\\037')"
printf '%s\\n' "$*" >> "$XR_STUB_LOG"
case "$1" in
    send) exit "${XR_STUB_RC:-0}" ;;
esac
exit 0
"""


class DiscordReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="discord-report-test-")
        self.stub = os.path.join(self.tmp, "stub-notify")
        with open(self.stub, "w") as fh:
            fh.write(STUB_SH)
        os.chmod(self.stub, 0o755)
        self.log = os.path.join(self.tmp, "stub.log")

    def tearDown(self):
        subprocess.run(["rm", "-rf", self.tmp], check=False)

    def run_report(self, *args, **env_extra):
        env = dict(os.environ, XR_STUB_LOG=self.log)
        env.pop("DISCORD_NOTIFY_BIN", None)
        env.update(env_extra)
        return subprocess.run([str(SCRIPT), *args], env=env,
                              capture_output=True, text=True)

    def calls(self):
        with open(self.log) as fh:
            return [line.split("\x1f") for line in fh.read().splitlines()]

    def sandbox_wrapper(self):
        """Copy the wrapper into a bare tree with no fleet adjacency."""
        import shutil
        tree = os.path.join(self.tmp, "bare", "discord-reporting", "scripts")
        os.makedirs(tree)
        dst = os.path.join(tree, "discord-report")
        shutil.copy(SCRIPT, dst)
        os.chmod(dst, 0o755)
        return dst

    def test_level_mapping(self):
        mapping = {
            "start": "info",
            "milestone": "info",
            "finish": "success",
        }
        for cmd, level in mapping.items():
            with self.subTest(cmd=cmd):
                r = self.run_report(cmd, "did the thing",
                                    DISCORD_NOTIFY_BIN=self.stub)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.calls()[-1],
                                 ["send", "--level", level, "did the thing"])

    def test_level_override_and_title(self):
        r = self.run_report("finish", "--level", "warning",
                            "--title", "T1", "partial", 
                            DISCORD_NOTIFY_BIN=self.stub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls()[-1],
                         ["send", "--level", "warning", "--title", "T1",
                          "partial"])

    def test_stdin_passthrough(self):
        r = subprocess.run(
            [str(SCRIPT), "finish", "--stdin", "--title", "T2"],
            input="long report body",
            env=dict(os.environ, DISCORD_NOTIFY_BIN=self.stub,
                     XR_STUB_LOG=self.log),
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls()[-1],
                         ["send", "--level", "success", "--title", "T2",
                          "--stdin"])

    def test_status_is_no_send(self):
        r = self.run_report("status", DISCORD_NOTIFY_BIN=self.stub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls(), [["status"]])

    def test_missing_notify_fails_closed_2(self):
        # bare sandbox: no adjacency sibling, no PATH candidate
        dst = self.sandbox_wrapper()
        env = dict(os.environ, XR_STUB_LOG=self.log, PATH="/usr/bin:/bin")
        env.pop("DISCORD_NOTIFY_BIN", None)
        r = subprocess.run([dst, "start", "msg"], env=env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no discord-notify", r.stderr)

    def test_broken_override_fails_closed_2(self):
        r = self.run_report("start", "msg",
                            DISCORD_NOTIFY_BIN="/no/such/notify")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not executable", r.stderr)

    def test_unknown_command_and_bare_invocation(self):
        self.assertEqual(self.run_report("frobnicate",
                                         DISCORD_NOTIFY_BIN=self.stub).returncode, 2)
        self.assertEqual(self.run_report(DISCORD_NOTIFY_BIN=self.stub).returncode, 2)

    def test_fleet_adjacency_resolution(self):
        # mirror the installed skill layout: <tmp>/skills/discord-reporting/
        # scripts/discord-report + <tmp>/skills/discord-notify/scripts/notify
        import shutil
        tree = os.path.join(self.tmp, "skills")
        os.makedirs(os.path.join(tree, "discord-reporting", "scripts"))
        os.makedirs(os.path.join(tree, "discord-notify", "scripts"))
        shutil.copy(SCRIPT, os.path.join(tree, "discord-reporting",
                                         "scripts", "discord-report"))
        os.chmod(os.path.join(tree, "discord-reporting", "scripts",
                              "discord-report"), 0o755)
        shutil.copy(self.stub, os.path.join(tree, "discord-notify",
                                            "scripts", "discord-notify"))
        env = dict(os.environ)
        env.pop("DISCORD_NOTIFY_BIN", None)
        env["XR_STUB_LOG"] = self.log
        r = subprocess.run(
            [os.path.join(tree, "discord-reporting", "scripts",
                          "discord-report"), "start", "via adjacency"],
            env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls()[-1],
                         ["send", "--level", "info", "via adjacency"])

    def test_to_targets_named_webhook(self) -> None:
        r = self.run_report("start", "--to", "general", "hello there",
                            DISCORD_NOTIFY_BIN=self.stub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls()[-1],
                         ["send", "--level", "info", "--to", "general",
                          "hello there"])

    def test_status_to_named_forwards(self) -> None:
        r = self.run_report("status", "--to", "music",
                            DISCORD_NOTIFY_BIN=self.stub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.calls()[-1], ["status", "--to", "music"])


if __name__ == "__main__":
    unittest.main()
