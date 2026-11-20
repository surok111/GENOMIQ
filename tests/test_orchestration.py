"""Prefect ingestion flows. They queue changes and do not publish them."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def _schedule(deployment) -> tuple[str, str]:
    candidates = []
    direct = getattr(deployment, "schedule", None)
    if direct is not None:
        candidates.append(direct)
    for item in getattr(deployment, "schedules", None) or []:
        candidates.append(getattr(item, "schedule", item))
    for schedule in candidates:
        cron = getattr(schedule, "cron", None)
        timezone = getattr(schedule, "timezone", None)
        if cron and timezone:
            return cron, timezone
    raise AssertionError(f"No UTC cron on {deployment!r}")


class FlowContractTest(unittest.TestCase):
    def test_schedules_and_retries_do_not_publish(self):
        from orchestration.flows import CLINVAR_CRON, CPIC_CRON, clinvar_ingest_flow, cpic_ingest_flow, deployments

        self.assertEqual(CLINVAR_CRON, "0 2 * * 2")
        self.assertEqual(CPIC_CRON, "0 3 * * *")
        self.assertEqual(clinvar_ingest_flow.retries, 2)
        self.assertEqual(cpic_ingest_flow.retries, 2)
        self.assertEqual(clinvar_ingest_flow.retry_delay_seconds, 60)
        self.assertEqual(cpic_ingest_flow.retry_delay_seconds, 60)
        built = {item.name: _schedule(item) for item in deployments()}
        self.assertEqual(
            built,
            {
                "clinvar-tuesday": (CLINVAR_CRON, "UTC"),
                "cpic-daily": (CPIC_CRON, "UTC"),
            },
        )
        source = (ROOT / "src" / "orchestration" / "flows.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = [node.module for node in tree.body if isinstance(node, ast.ImportFrom)]
        self.assertNotIn("kb_version.publish", imported)
        self.assertNotIn("publish_approved", source)

    def test_clinvar_success_and_cpic_success_do_not_publish(self):
        from orchestration.flows import clinvar_ingest_flow, cpic_ingest_flow

        published = []

        def reject_publish(*args, **kwargs):
            published.append(args)
            raise AssertionError("ingestion published a clinical change")

        with patch("kb_version.publish.publish_approved", reject_publish):
            with patch(
                "clinvar_ingest.pipeline.ingest_clinvar",
                return_value={"inserted": 1, "updated": 0, "unchanged": 4},
            ) as clinvar:
                summary = clinvar_ingest_flow.fn(
                    source="fixture.tsv",
                    database_url="postgresql://user:local-test@localhost/kb",
                )
            self.assertEqual(summary["inserted"], 1)
            clinvar.assert_called_once()
            self.assertEqual(clinvar.call_args.kwargs["source"], "fixture.tsv")

            async def cpic(**kwargs):
                return {"guidelines_inserted": 2, "recommendations_inserted": 3}

            with patch("cpic_ingest.pipeline.ingest_cpic", cpic):
                cpic_summary = cpic_ingest_flow.fn(database_url="postgresql://user:local-test@localhost/kb")
            self.assertEqual(cpic_summary["guidelines_inserted"], 2)
        self.assertEqual(published, [])

    def test_failure_notifies_without_secrets_and_retries(self):
        from orchestration.flows import clinvar_ingest_flow
        from orchestration.notify import set_notifier

        notes = []

        class Capture:
            def failed(self, flow_name, error_class):
                notes.append((flow_name, error_class))

        set_notifier(Capture())
        attempts = {"n": 0}

        def flaky(**kwargs):
            attempts["n"] += 1
            if "secret-password" in str(kwargs.get("database_url")):
                raise ConnectionError("postgresql://secret-password timed out")
            raise ConnectionError("temporary")

        try:
            with patch("clinvar_ingest.pipeline.ingest_clinvar", flaky):
                with self.assertRaises(ConnectionError):
                    clinvar_ingest_flow.fn(database_url="postgresql://user:secret-password@localhost/kb")
            self.assertEqual(notes, [("clinvar-ingest", "ConnectionError")])
            self.assertNotIn("secret-password", notes[0][1])

            notes.clear()
            attempts["n"] = 0

            def recover(**kwargs):
                attempts["n"] += 1
                if attempts["n"] < 3:
                    raise ConnectionError("temporary")
                return {"inserted": 0, "updated": 0, "unchanged": 1}

            with patch("clinvar_ingest.pipeline.ingest_clinvar", recover):
                retried = clinvar_ingest_flow.with_options(retry_delay_seconds=0)(
                    source="fixture.tsv",
                    database_url="postgresql://user:local-test@localhost/kb",
                )
            self.assertEqual(attempts["n"], 3)
            self.assertEqual(retried["unchanged"], 1)
            self.assertEqual(notes, [("clinvar-ingest", "ConnectionError"), ("clinvar-ingest", "ConnectionError")])
        finally:
            from orchestration.notify import LogNotifier

            set_notifier(LogNotifier())


class RuntimeContractTest(unittest.TestCase):
    def test_serve_command_registers_both_utc_schedules(self):
        from orchestration.flows import deployment_specs, serve_ingestions

        specs = {item["name"]: item for item in deployment_specs()}
        self.assertEqual(specs["clinvar-tuesday"]["cron"], "0 2 * * 2")
        self.assertEqual(specs["cpic-daily"]["cron"], "0 3 * * *")
        self.assertEqual({item["timezone"] for item in specs.values()}, {"UTC"})
        self.assertEqual({item["retries"] for item in specs.values()}, {2})
        self.assertEqual({item["retry_delay_seconds"] for item in specs.values()}, {60})

        with patch("orchestration.flows.serve") as serve:
            with patch("orchestration.flows.configure_notifier") as configure:
                serve_ingestions()
        configure.assert_called_once()
        served = {item.name: _schedule(item) for item in serve.call_args.args}
        self.assertEqual(
            served,
            {
                "clinvar-tuesday": ("0 2 * * 2", "UTC"),
                "cpic-daily": ("0 3 * * *", "UTC"),
            },
        )
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        runner = (ROOT / "run.py").read_text(encoding="utf-8")
        self.assertIn("python run.py orchestrate", readme)
        self.assertIn("orchestrate", runner)
        self.assertIn("Ctrl+C", readme)

    def test_check_command_does_not_start_the_scheduler(self):
        env = os.environ.copy()
        env["DATABASE_URL"] = ""
        env.pop("ORCHESTRATION_FAILURE_WEBHOOK_URL", None)
        completed = subprocess.run(
            [sys.executable, str(ROOT / "run.py"), "orchestrate", "--check"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("does not start the scheduler", completed.stdout)
        payload = json.loads(completed.stdout.split("This check", 1)[0])
        names = {item["name"]: (item["cron"], item["timezone"]) for item in payload["deployments"]}
        self.assertEqual(
            names,
            {
                "clinvar-tuesday": ("0 2 * * 2", "UTC"),
                "cpic-daily": ("0 3 * * *", "UTC"),
            },
        )


class FailureNotificationTest(unittest.TestCase):
    def tearDown(self):
        from orchestration.notify import LogNotifier, set_notifier

        set_notifier(LogNotifier())

    def test_missing_webhook_stays_on_the_log_and_hides_the_exception_text(self):
        from orchestration.notify import configure_notifier, notify_failure

        with patch("orchestration.notify._env_file_value", return_value=""):
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop("ORCHESTRATION_FAILURE_WEBHOOK_URL", None)
                with patch("orchestration.notify.urllib.request.urlopen") as urlopen:
                    with self.assertLogs("orchestration", level="INFO") as captured:
                        configure_notifier()
                        notify_failure(
                            "clinvar-ingest",
                            RuntimeError("postgresql://user:secret-password@localhost/kb"),
                        )
        urlopen.assert_not_called()
        text = "\n".join(captured.output)
        self.assertIn("log-only", text)
        self.assertIn("error_class=RuntimeError", text)
        self.assertNotIn("secret-password", text)

    def test_webhook_posts_the_class_name_and_a_failed_post_is_not_fatal(self):
        from orchestration.notify import configure_notifier, notify_failure

        with patch("orchestration.notify._env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {"ORCHESTRATION_FAILURE_WEBHOOK_URL": "https://hooks.example/replace-me"},
                clear=False,
            ):
                with patch("orchestration.notify.urllib.request.urlopen") as urlopen:
                    urlopen.return_value.__enter__.return_value.read.return_value = b""
                    configure_notifier()
                    notify_failure("cpic-ingest", ConnectionError("token secret-password"))
                    sent = urlopen.call_args.args[0]
                    self.assertEqual(sent.full_url, "https://hooks.example/replace-me")
                    self.assertEqual(
                        json.loads(sent.data.decode("utf-8")),
                        {"flow": "cpic-ingest", "error_class": "ConnectionError"},
                    )
                    urlopen.side_effect = OSError("webhook secret-password")
                    with self.assertLogs("orchestration", level="ERROR") as captured:
                        notify_failure("cpic-ingest", ConnectionError("secret-password"))
        text = "\n".join(captured.output)
        self.assertIn("error_class=OSError", text)
        self.assertNotIn("secret-password", text)

    def test_non_http_webhook_is_ignored(self):
        import orchestration.notify as notify

        with patch("orchestration.notify._env_file_value", return_value=""):
            with patch.dict(
                os.environ,
                {"ORCHESTRATION_FAILURE_WEBHOOK_URL": "file:///tmp/hook"},
                clear=False,
            ):
                with self.assertLogs("orchestration", level="ERROR") as captured:
                    notify.configure_notifier()
        self.assertIsInstance(notify.notifier, notify.LogNotifier)
        self.assertIn("error_class=ValueError", "\n".join(captured.output))
        self.assertNotIn("file://", "\n".join(captured.output))
