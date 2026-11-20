"""Failure notification for ingestion flows.

The default writes a log line with the flow name and exception class. Set
``ORCHESTRATION_FAILURE_WEBHOOK_URL`` to also POST that same pair as JSON.
The exception message, database URL, and webhook URL are not logged or sent.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.request
from pathlib import Path

logger = logging.getLogger("orchestration")
_ENV_NAME = "ORCHESTRATION_FAILURE_WEBHOOK_URL"
_ROOT = Path(__file__).resolve().parents[2]


class LogNotifier:
    def failed(self, flow_name: str, error_class: str) -> None:
        logger.error("ingestion flow failed flow=%s error_class=%s", flow_name, error_class)


class WebhookNotifier:
    """Log the failure, then POST ``{"flow", "error_class"}`` to the configured URL."""

    def __init__(self, url: str) -> None:
        self._url = url

    def failed(self, flow_name: str, error_class: str) -> None:
        LogNotifier().failed(flow_name, error_class)
        body = json.dumps({"flow": flow_name, "error_class": error_class}).encode("utf-8")
        request = urllib.request.Request(
            self._url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                response.read()
        except Exception as exc:
            logger.error(
                "ingestion failure webhook failed flow=%s error_class=%s",
                flow_name,
                type(exc).__name__,
            )


notifier: LogNotifier | WebhookNotifier | object = LogNotifier()


def set_notifier(candidate) -> None:
    global notifier
    notifier = candidate


def _env_file_value(name: str) -> str:
    path = _ROOT / ".env"
    if not path.is_file():
        return ""
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() == name:
            return value.strip().strip('"').strip("'")
    return ""


def webhook_url() -> str:
    """Return the configured webhook, or an empty string when notifications stay log-only."""
    value = (os.environ.get(_ENV_NAME) or "").strip()
    if value:
        return value
    return _env_file_value(_ENV_NAME)


def configure_notifier() -> None:
    """Select the notifier. A missing or non-HTTP URL stays on the log notifier."""
    url = webhook_url()
    if not url:
        set_notifier(LogNotifier())
        logger.info("ingestion failure notifications are log-only")
        return
    if not url.startswith(("https://", "http://")):
        set_notifier(LogNotifier())
        logger.error("ingestion failure webhook is not an http URL error_class=ValueError")
        return
    set_notifier(WebhookNotifier(url))


def notify_failure(flow_name: str, exc: BaseException) -> None:
    try:
        notifier.failed(flow_name, type(exc).__name__)
    except Exception as hook_exc:
        logger.error(
            "ingestion failure notifier raised flow=%s error_class=%s",
            flow_name,
            type(hook_exc).__name__,
        )
