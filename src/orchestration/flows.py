"""Scheduled ClinVar and CPIC ingestion.

The flows call the existing ingest functions. They do not approve or publish
review items. Ingestion remains idempotent, so a Prefect retry does not insert
a second copy of an unchanged source record.
"""

from __future__ import annotations

import logging

from prefect import flow, get_run_logger, serve
from prefect.schedules import Cron

from .notify import configure_notifier, notify_failure

CLINVAR_CRON = "0 2 * * 2"
CPIC_CRON = "0 3 * * *"
SCHEDULE_TIMEZONE = "UTC"
logger = logging.getLogger("orchestration")


def _logger():
    try:
        return get_run_logger()
    except Exception:
        return logger


@flow(name="clinvar-ingest", retries=2, retry_delay_seconds=60)
def clinvar_ingest_flow(source: str | None = None, database_url: str | None = None) -> dict:
    """Ingest ClinVar into staging and the review queue. Does not publish."""
    flow_logger = _logger()
    try:
        from clinvar_ingest.pipeline import ingest_clinvar
        from dbconfig import knowledge_database_url, password_is_placeholder

        url = database_url or knowledge_database_url()
        if not url or password_is_placeholder(url):
            raise RuntimeError("KNOWLEDGE_DATABASE_URL is not configured")
        summary = ingest_clinvar(database_url=url, source=source)
        flow_logger.info(
            "clinvar ingest finished inserted=%s updated=%s unchanged=%s",
            summary.get("inserted"),
            summary.get("updated"),
            summary.get("unchanged"),
        )
        return summary
    except Exception as exc:
        notify_failure("clinvar-ingest", exc)
        flow_logger.error("clinvar ingest failed error_class=%s", type(exc).__name__)
        raise


@flow(name="cpic-ingest", retries=2, retry_delay_seconds=60)
def cpic_ingest_flow(database_url: str | None = None) -> dict:
    """Ingest CPIC into staging and the review queue. Does not publish."""
    import asyncio

    flow_logger = _logger()
    try:
        from cpic_ingest.pipeline import ingest_cpic
        from dbconfig import knowledge_database_url, password_is_placeholder

        url = database_url or knowledge_database_url()
        if not url or password_is_placeholder(url):
            raise RuntimeError("KNOWLEDGE_DATABASE_URL is not configured")
        summary = asyncio.run(ingest_cpic(database_url=url))
        flow_logger.info(
            "cpic ingest finished guidelines_inserted=%s recommendations_inserted=%s",
            summary.get("guidelines_inserted"),
            summary.get("recommendations_inserted"),
        )
        return summary
    except Exception as exc:
        notify_failure("cpic-ingest", exc)
        flow_logger.error("cpic ingest failed error_class=%s", type(exc).__name__)
        raise


def deployment_specs() -> list[dict]:
    """Schedules the in-process runner must serve. Timezone is IANA UTC."""
    return [
        {
            "name": "clinvar-tuesday",
            "flow": "clinvar-ingest",
            "cron": CLINVAR_CRON,
            "timezone": SCHEDULE_TIMEZONE,
            "retries": clinvar_ingest_flow.retries,
            "retry_delay_seconds": clinvar_ingest_flow.retry_delay_seconds,
        },
        {
            "name": "cpic-daily",
            "flow": "cpic-ingest",
            "cron": CPIC_CRON,
            "timezone": SCHEDULE_TIMEZONE,
            "retries": cpic_ingest_flow.retries,
            "retry_delay_seconds": cpic_ingest_flow.retry_delay_seconds,
        },
    ]


def deployments():
    """Deployments for ``python run.py orchestrate``. Records alone do not execute runs."""
    by_name = {spec["name"]: spec for spec in deployment_specs()}
    return [
        clinvar_ingest_flow.to_deployment(
            name="clinvar-tuesday",
            schedule=Cron(by_name["clinvar-tuesday"]["cron"], timezone=SCHEDULE_TIMEZONE),
            paused=False,
        ),
        cpic_ingest_flow.to_deployment(
            name="cpic-daily",
            schedule=Cron(by_name["cpic-daily"]["cron"], timezone=SCHEDULE_TIMEZONE),
            paused=False,
        ),
    ]


def serve_ingestions() -> None:
    """Block and serve both schedules in this process. Stop with Ctrl+C."""
    configure_notifier()
    serve(*deployments())
