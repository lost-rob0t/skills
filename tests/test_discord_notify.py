from __future__ import annotations

import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/discord-notify/scripts/discord-notify"

WEBHOOK_ID = "123456789012345678"
WEBHOOK_TOKEN = "AbCdEf-GhIjKlMnOpQrStUvWxYz0123456789abc"
WEBHOOK_URL = f"https://discord.com/api/webhooks/{WEBHOOK_ID}/{WEBHOOK_TOKEN}"
WEBHOOK_JSON = {"id": WEBHOOK_ID, "name": "agent-hook"}
MASKED_ID = "1234…5678"
TRUNCATION_MARKER = "\n…[truncated]"
SHA40 = "0123456789abcdef0123456789abcdef01234567"


def load_module(name: str, relative: str):
    import importlib.util
    from importlib.machinery import SourceFileLoader
    path = ROOT / relative
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_file_location(name, path, loader=loader)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    loader.exec_module(module)
    return module


dn = load_module("discord_notify", "skills/discord-notify/scripts/discord-notify")


class FakeResponse:
    def __init__(self, payload: bytes = b"", status: int = 200) -> None:
        self._payload = payload
        self.status = status
        self.headers = {}

    def read(self) -> bytes:
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        return None


class BaseCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.home = root / "home"
        self.config = root / "config"
        self.repo = root / "repo"
        self.home.mkdir()
        self.config.mkdir()
        self.repo.mkdir()
        self.user_file = self.config / "discord-notify" / "webhook.url"
        self.repo_file = self.repo / ".local" / "webhooks" / "discord.url"
        patcher = mock.patch.dict(os.environ, {
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.config),
            "DISCORD_NOTIFY_WEBHOOK_URL": "",
        })
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_main(self, *argv: str, stdin: str = "") -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["discord-notify", *argv]), \
                mock.patch.object(sys, "stdin", io.StringIO(stdin)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = dn.main(list(argv))
        streams = "\n".join((out.getvalue(), err.getvalue()))
        self.assertNotIn(WEBHOOK_URL, streams, "webhook URL leaked into output")
        self.assertNotIn(WEBHOOK_TOKEN, streams, "webhook token leaked into output")
        return status, out.getvalue(), err.getvalue()

    def write_file(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def patch_urlopen(self, side_effect) -> None:
        patcher = mock.patch.object(urllib.request, "urlopen", side_effect=side_effect)
        patcher.start()
        self.addCleanup(patcher.stop)


class SanitizeTests(unittest.TestCase):
    def test_webhook_url_redacted(self) -> None:
        result = dn.sanitize_message(f"see {WEBHOOK_URL} for details")
        self.assertEqual(result, "see [redacted-webhook] for details")

    def test_authorization_redacted(self) -> None:
        self.assertEqual(dn.sanitize_message("Authorization: Bearer sk-live-123"), "[redacted]")

    def test_authorization_without_bearer_redacted(self) -> None:
        self.assertEqual(dn.sanitize_message("authorization: Basic-abc123"), "[redacted]")

    def test_bearer_redacted(self) -> None:
        self.assertEqual(dn.sanitize_message("bearer  abc123def"), "[redacted]")

    def test_credential_assignment_redacted(self) -> None:
        self.assertEqual(dn.sanitize_message("token=ghp_abc123"), "[redacted]")
        self.assertEqual(dn.sanitize_message("API_KEY: sk-xyz"), "[redacted]")
        self.assertEqual(dn.sanitize_message("password = hunter2"), "[redacted]")

    def test_long_hex_run_redacted(self) -> None:
        result = dn.sanitize_message("digest " + "f" * 64 + " end")
        self.assertEqual(result, "digest [redacted-secret] end")

    def test_long_base64_run_redacted(self) -> None:
        result = dn.sanitize_message("blob " + "A" * 50 + " end")
        self.assertEqual(result, "blob [redacted-secret] end")

    def test_forty_char_non_hex_run_redacted(self) -> None:
        result = dn.sanitize_message("blob " + "Z9" * 20 + " end")
        self.assertEqual(result, "blob [redacted-secret] end")

    def test_pure_alpha_word_run_survives(self) -> None:
        # tool lists and path runs are not secrets: no digits, no hex
        result = dn.sanitize_message(
            "runners (pi/opencode/claude/codex/zara/agentProlog) shipped")
        self.assertEqual(
            result, "runners (pi/opencode/claude/codex/zara/agentProlog) shipped")

    def test_git_sha_survives(self) -> None:
        result = dn.sanitize_message(f"built {SHA40} ok")
        self.assertEqual(result, f"built {SHA40} ok")

    def test_short_hex_survives(self) -> None:
        result = dn.sanitize_message("head deadbeef1234 done")
        self.assertEqual(result, "head deadbeef1234 done")

    def test_home_path_rewritten(self) -> None:
        self.assertEqual(dn.sanitize_message("log at /home/alice/projects/site/x"), "log at ~/projects/site/x")

    def test_newline_runs_collapsed(self) -> None:
        self.assertEqual(dn.sanitize_message("a\n\n\n\n\n\nb"), "a\n\n\nb")
        self.assertEqual(dn.sanitize_message("a\n\n\nb"), "a\n\n\nb")

    def test_truncation(self) -> None:
        filler = "word " * 600
        result = dn.sanitize_message(filler)
        self.assertEqual(len(result), 1900 + len(TRUNCATION_MARKER))
        self.assertTrue(result.endswith(TRUNCATION_MARKER))
        self.assertEqual(dn.sanitize_message("word " * 380), "word " * 380)


class PayloadTests(unittest.TestCase):
    def test_payload_shape(self) -> None:
        payload = dn.build_payload("hello")
        self.assertEqual(payload, {"content": "hello", "allowed_mentions": {"parse": []}})

    def test_compose_prefix_and_title(self) -> None:
        self.assertEqual(dn.compose_content("done", "Deploy", "success"), "[ok] Deploy: done")
        self.assertEqual(dn.compose_content("started"), "[info] started")
        self.assertEqual(dn.compose_content("down", None, "error"), "[error] down")
        self.assertEqual(dn.compose_content("slow", None, "warning"), "[warn] slow")

    def test_compose_sanitizes_title_and_message(self) -> None:
        content = dn.compose_content(f"report {WEBHOOK_URL}", "secret token=abc", "info")
        self.assertNotIn(WEBHOOK_URL, content)
        self.assertNotIn("token=abc", content)


class ResolutionTests(BaseCase):
    def test_no_source_resolves(self) -> None:
        self.assertEqual(dn.resolve_webhook_url(cwd=str(self.repo)), (None, None))

    def test_user_file_resolves(self) -> None:
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        url, source = dn.resolve_webhook_url(cwd=str(self.repo))
        self.assertEqual(url, WEBHOOK_URL)
        self.assertEqual(source, str(self.user_file))

    def test_flag_file_wins_over_everything(self) -> None:
        flag = Path(self.tmp.name) / "flag.url"
        self.write_file(flag, f"https://discord.com/api/webhooks/111111111111111111/t\n")
        self.write_file(self.repo_file, "https://discord.com/api/webhooks/222222222222222222/t\n")
        self.write_file(self.user_file, "https://discord.com/api/webhooks/333333333333333333/t\n")
        url, source = dn.resolve_webhook_url(str(flag), cwd=str(self.repo))
        self.assertEqual(url, "https://discord.com/api/webhooks/111111111111111111/t")
        self.assertIn(str(flag), source)

    def test_env_wins_over_repo_and_user(self) -> None:
        self.write_file(self.repo_file, "https://discord.com/api/webhooks/222222222222222222/t\n")
        self.write_file(self.user_file, "https://discord.com/api/webhooks/333333333333333333/t\n")
        with mock.patch.dict(os.environ, {dn.ENV_VAR: "https://discord.com/api/webhooks/444444444444444444/t"}):
            url, source = dn.resolve_webhook_url(cwd=str(self.repo))
        self.assertEqual(url, "https://discord.com/api/webhooks/444444444444444444/t")
        self.assertEqual(source, dn.ENV_VAR)

    def test_repo_file_wins_over_user(self) -> None:
        self.write_file(self.repo_file, "https://discord.com/api/webhooks/222222222222222222/t\n")
        self.write_file(self.user_file, "https://discord.com/api/webhooks/333333333333333333/t\n")
        url, source = dn.resolve_webhook_url(cwd=str(self.repo))
        self.assertEqual(url, "https://discord.com/api/webhooks/222222222222222222/t")
        self.assertEqual(source, str(self.repo_file))

    def test_repo_file_found_walking_up(self) -> None:
        self.write_file(self.repo_file, WEBHOOK_URL + "\n")
        deep = self.repo / "sub" / "deep"
        deep.mkdir(parents=True)
        url, source = dn.resolve_webhook_url(cwd=str(deep))
        self.assertEqual(url, WEBHOOK_URL)
        self.assertEqual(source, str(self.repo_file))

    def test_empty_and_missing_files_are_skipped(self) -> None:
        self.write_file(self.repo_file, "   \n")
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        url, source = dn.resolve_webhook_url(cwd=str(self.repo))
        self.assertEqual(url, WEBHOOK_URL)
        self.assertEqual(source, str(self.user_file))

    def test_missing_flag_file_falls_through(self) -> None:
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        url, _source = dn.resolve_webhook_url(str(self.tmp.name) + "/absent.url", cwd=str(self.repo))
        self.assertEqual(url, WEBHOOK_URL)


class InitTests(BaseCase):
    def get_validation(self, request: urllib.request.Request, timeout: float = None) -> FakeResponse:
        self.assertEqual(request.get_method(), "GET")
        return FakeResponse(json.dumps(WEBHOOK_JSON).encode())

    def mode_of(self, path: Path) -> int:
        return stat.S_IMODE(path.stat().st_mode)

    def test_happy_path_user_scope(self) -> None:
        self.patch_urlopen(self.get_validation)
        status, out, _err = self.run_main("init", "--url", WEBHOOK_URL)
        self.assertEqual(status, 0, out)
        self.assertEqual(self.user_file.read_text().strip(), WEBHOOK_URL)
        self.assertEqual(self.mode_of(self.user_file), 0o600)
        self.assertEqual(self.mode_of(self.user_file.parent), 0o700)
        self.assertIn("agent-hook", out)
        self.assertIn(MASKED_ID, out)
        self.assertIn(str(self.user_file), out)
        self.assertIn("0600", out)
        self.assertNotIn(WEBHOOK_ID, out)

    def test_url_from_stdin(self) -> None:
        self.patch_urlopen(self.get_validation)
        status, _out, _err = self.run_main("init", "--url", "-", stdin=WEBHOOK_URL + "\n")
        self.assertEqual(status, 0)
        self.assertEqual(self.user_file.read_text().strip(), WEBHOOK_URL)

    def test_url_from_url_file(self) -> None:
        source = Path(self.tmp.name) / "elsewhere.url"
        self.write_file(source, WEBHOOK_URL + "\n")
        self.patch_urlopen(self.get_validation)
        status, _out, _err = self.run_main("init", "--url-file", str(source))
        self.assertEqual(status, 0)
        self.assertEqual(self.user_file.read_text().strip(), WEBHOOK_URL)

    def test_repo_scope(self) -> None:
        self.patch_urlopen(self.get_validation)
        with contextlib.chdir(self.repo):
            status, _out, _err = self.run_main("init", "--url", WEBHOOK_URL, "--scope", "repo")
        self.assertEqual(status, 0)
        self.assertEqual(self.repo_file.read_text().strip(), WEBHOOK_URL)
        self.assertEqual(self.mode_of(self.repo_file), 0o600)

    def test_existing_file_requires_force(self) -> None:
        self.write_file(self.user_file, "https://discord.com/api/webhooks/999999999999999999/old\n")
        self.patch_urlopen(self.get_validation)
        with contextlib.chdir(self.repo):
            status, _out, err = self.run_main("init", "--url", WEBHOOK_URL)
        self.assertEqual(status, 1)
        self.assertIn("--force", err)
        self.assertIn("999999999999999999", self.user_file.read_text())
        status, _out, _err = self.run_main("init", "--url", WEBHOOK_URL, "--force")
        self.assertEqual(status, 0)
        self.assertEqual(self.user_file.read_text().strip(), WEBHOOK_URL)

    def test_bad_status_fails_closed(self) -> None:
        def deny(request: urllib.request.Request, timeout: float = None) -> FakeResponse:
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, io.BytesIO(b'{"message": "Unknown Webhook"}'))

        self.patch_urlopen(deny)
        status, _out, err = self.run_main("init", "--url", WEBHOOK_URL)
        self.assertEqual(status, 1)
        self.assertIn("404", err)
        self.assertFalse(self.user_file.exists())
        self.assertNotIn("Unknown Webhook", err)

    def test_invalid_json_fails_closed(self) -> None:
        self.patch_urlopen(lambda request, timeout=None: FakeResponse(b"<html>not json</html>"))
        status, _out, err = self.run_main("init", "--url", WEBHOOK_URL)
        self.assertEqual(status, 1)
        self.assertIn("invalid JSON", err)
        self.assertFalse(self.user_file.exists())

    def test_missing_id_fails_closed(self) -> None:
        self.patch_urlopen(lambda request, timeout=None: FakeResponse(json.dumps({"name": "agent-hook"}).encode()))
        status, _out, err = self.run_main("init", "--url", WEBHOOK_URL)
        self.assertEqual(status, 1)
        self.assertFalse(self.user_file.exists())

    def test_no_url_is_usage_error(self) -> None:
        status, _out, err = self.run_main("init")
        self.assertEqual(status, 2)
        self.assertIn("--url", err)
        self.assertFalse(self.user_file.exists())


class SendTests(BaseCase):
    def setUp(self) -> None:
        super().setUp()
        patcher = mock.patch.dict(os.environ, {dn.ENV_VAR: WEBHOOK_URL})
        patcher.start()
        self.addCleanup(patcher.stop)

    def capture_post(self, payload_status: int = 204, payload: bytes = b"") -> list[urllib.request.Request]:
        requests: list[urllib.request.Request] = []

        def post(request: urllib.request.Request, timeout: float = None) -> FakeResponse:
            requests.append(request)
            return FakeResponse(payload, payload_status)

        self.patch_urlopen(post)
        return requests

    def test_send_204_delivers(self) -> None:
        requests = self.capture_post(payload_status=204)
        status, out, _err = self.run_main("send", "--title", "Build", "--level", "success", f"see {WEBHOOK_URL}", "done")
        self.assertEqual(status, 0, out)
        self.assertIn("delivered (HTTP 204)", out)
        request = requests[0]
        self.assertEqual(request.get_method(), "POST")
        body = json.loads(request.data)
        self.assertEqual(body["content"], "[ok] Build: see [redacted-webhook] done")
        self.assertEqual(body["allowed_mentions"], {"parse": []})

    def test_post_carries_user_agent(self) -> None:
        # Discord's Cloudflare rejects the python-urllib default User-Agent
        # with error 1010; every request must declare its own UA.
        requests = self.capture_post(payload_status=204)
        status, _out, _err = self.run_main("send", "hello")
        self.assertEqual(status, 0)
        agent = requests[0].get_header("User-agent")
        self.assertTrue(agent)
        self.assertNotIn("Python-urllib", agent)

    def test_validation_request_carries_user_agent(self) -> None:
        seen: list[urllib.request.Request] = []

        def get_validation(request: urllib.request.Request, timeout: float = None) -> FakeResponse:
            seen.append(request)
            return FakeResponse(json.dumps(WEBHOOK_JSON).encode())

        self.patch_urlopen(get_validation)
        self.assertIsNotNone(dn.validate_webhook(WEBHOOK_URL))
        agent = seen[0].get_header("User-agent")
        self.assertTrue(agent)
        self.assertNotIn("Python-urllib", agent)

    def test_argv_wins_over_stdin(self) -> None:
        requests = self.capture_post()
        status, _out, _err = self.run_main("send", "--stdin", "from argv", stdin="from stdin\n")
        self.assertEqual(status, 0)
        self.assertIn("from argv", json.loads(requests[0].data)["content"])

    def test_stdin_message(self) -> None:
        requests = self.capture_post()
        status, _out, _err = self.run_main("send", "--stdin", stdin="multi\nline\nbody\n")
        self.assertEqual(status, 0)
        self.assertIn("multi\nline\nbody", json.loads(requests[0].data)["content"])

    def test_dash_reads_stdin(self) -> None:
        requests = self.capture_post()
        status, _out, _err = self.run_main("send", "-", stdin="piped body\n")
        self.assertEqual(status, 0)
        self.assertIn("piped body", json.loads(requests[0].data)["content"])

    def test_http_400_reports_message(self) -> None:
        def reject(request: urllib.request.Request, timeout: float = None) -> FakeResponse:
            raise urllib.error.HTTPError(request.full_url, 400, "Bad Request", {},
                                         io.BytesIO(json.dumps({"message": "Cannot send an empty message"}).encode()))

        self.patch_urlopen(reject)
        status, _out, err = self.run_main("send", "hello")
        self.assertEqual(status, 1)
        self.assertIn("400", err)
        self.assertIn("Cannot send an empty message", err)

    def test_transport_failure_is_exit_1(self) -> None:
        self.patch_urlopen(mock.Mock(side_effect=urllib.error.URLError("connection refused")))
        status, _out, err = self.run_main("send", "hello")
        self.assertEqual(status, 1)
        self.assertIn("connection refused", err)

    def test_missing_url_exits_2_with_hint(self) -> None:
        with mock.patch.dict(os.environ, {dn.ENV_VAR: ""}):
            status, _out, err = self.run_main("send", "hello")
        self.assertEqual(status, 2)
        self.assertIn("init", err)

    def test_empty_message_is_usage_error(self) -> None:
        status, _out, _err = self.run_main("send")
        self.assertEqual(status, 2)


class StatusTests(BaseCase):
    def test_status_masks_env_source(self) -> None:
        with mock.patch.dict(os.environ, {dn.ENV_VAR: WEBHOOK_URL}):
            status, out, _err = self.run_main("status")
        self.assertEqual(status, 0)
        self.assertIn(dn.ENV_VAR, out)
        self.assertIn(MASKED_ID, out)
        self.assertNotIn(WEBHOOK_ID, out)

    def test_status_user_file(self) -> None:
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        status, out, _err = self.run_main("status")
        self.assertEqual(status, 0)
        self.assertIn(str(self.user_file), out)
        self.assertIn(MASKED_ID, out)

    def test_status_without_url_exits_2(self) -> None:
        status, _out, err = self.run_main("status")
        self.assertEqual(status, 2)
        self.assertIn("init", err)


class NamedWebhookTests(InitTests):
    """Multi-webhook support: --to NAME resolution, init, status listing.

    InitTests (not SendTests) is the base: SendTests' setUp pins
    DISCORD_NOTIFY_WEBHOOK_URL, which would shadow named resolution.
    """

    def capture_post(self, payload_status: int = 204, payload: bytes = b"") -> list[urllib.request.Request]:
        requests: list[urllib.request.Request] = []

        def post(request: urllib.request.Request, timeout: float = None) -> FakeResponse:
            requests.append(request)
            return FakeResponse(payload, payload_status)

        self.patch_urlopen(post)
        return requests

    def named_user_file(self, name: str) -> Path:
        return self.config / "discord-notify" / "webhooks" / f"{name}.url"

    def named_repo_file(self, name: str) -> Path:
        return self.repo / ".local" / "webhooks" / f"discord-{name}.url"

    def test_named_user_file_resolves(self) -> None:
        self.write_file(self.named_user_file("zara-updates"),
                        WEBHOOK_URL + "\n")
        url, source = dn.resolve_webhook_url(to_name="zara-updates",
                                             cwd=str(self.repo))
        self.assertEqual(url, WEBHOOK_URL)
        self.assertEqual(source, str(self.named_user_file("zara-updates")))

    def test_named_repo_file_resolves(self) -> None:
        self.write_file(self.named_repo_file("project-bot"), WEBHOOK_URL + "\n")
        url, source = dn.resolve_webhook_url(to_name="project-bot",
                                             cwd=str(self.repo))
        self.assertEqual(url, WEBHOOK_URL)
        self.assertEqual(source, str(self.named_repo_file("project-bot")))

    def test_named_ignores_default_files(self) -> None:
        # a named lookup must not fall back to the default webhook files
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        self.assertEqual(dn.resolve_webhook_url(to_name="music",
                                                cwd=str(self.repo)),
                         (None, None))

    def test_named_resolution_independent_per_name(self) -> None:
        self.write_file(self.named_user_file("music"),
                        "https://discord.com/api/webhooks/111111111111111111/m\n")
        self.write_file(self.named_user_file("general"),
                        "https://discord.com/api/webhooks/222222222222222222/g\n")
        url, _ = dn.resolve_webhook_url(to_name="general", cwd=str(self.repo))
        self.assertIn("222222222222222222", url)

    def test_send_to_named_webhook(self) -> None:
        self.write_file(self.named_user_file("general"), WEBHOOK_URL + "\n")
        self.capture_post()
        status, out, _err = self.run_main("send", "--to", "general", "hi")
        self.assertEqual(status, 0)
        self.assertIn("delivered", out)

    def test_send_to_missing_named_exits_2_with_hint(self) -> None:
        status, _out, err = self.run_main("send", "--to", "nope", "hi")
        self.assertEqual(status, 2)
        self.assertIn("no webhook 'nope' resolved", err)
        self.assertIn("--to nope", err)

    def test_send_rejects_bad_hook_name(self) -> None:
        status, _out, err = self.run_main("send", "--to", "Bad Name!", "hi")
        self.assertEqual(status, 2)
        self.assertIn("webhook name", err)

    def test_init_stores_named_webhook(self) -> None:
        self.patch_urlopen(self.get_validation)
        status, out, _err = self.run_main(
            "init", "--to", "zara-updates", "--url", WEBHOOK_URL)
        self.assertEqual(status, 0)
        self.assertTrue(self.named_user_file("zara-updates").exists())
        self.assertEqual(self.mode_of(self.named_user_file("zara-updates")), 0o600)
        self.assertEqual(self.mode_of(self.named_user_file("zara-updates").parent), 0o700)
        self.assertIn("zara-updates", out)

    def test_status_lists_named_webhooks(self) -> None:
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        self.write_file(self.named_user_file("general"), WEBHOOK_URL + "\n")
        self.write_file(self.named_user_file("music"), WEBHOOK_URL + "\n")
        status, out, _err = self.run_main("status")
        self.assertEqual(status, 0)
        self.assertIn("named webhooks:", out)
        self.assertIn("general", out)
        self.assertIn("music", out)

    def test_status_to_named_reports_that_hook(self) -> None:
        self.write_file(self.user_file, WEBHOOK_URL + "\n")
        self.write_file(self.named_user_file("music"),
                        "https://discord.com/api/webhooks/111111111111111111/m\n")
        status, out, _err = self.run_main("status", "--to", "music")
        self.assertEqual(status, 0)
        self.assertIn("1111…1111", out)


if __name__ == "__main__":
    unittest.main()
