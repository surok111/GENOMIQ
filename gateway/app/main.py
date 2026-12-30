import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app.api.endpoints import router
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.rate_limiter import RateLimitMiddleware
from app.core.redis_client import close_redis, init_redis
from app.core.telemetry import (
    RequestObservabilityMiddleware,
    setup_telemetry,
    shutdown_telemetry,
)
from app.db.session import engine, init_db
from app.workers.task_worker import SHUTDOWN_GRACE_SECONDS, run_worker

logger = get_logger("app.main")


def _review_router():
    """Review routes use the knowledge-base Postgres, not the task database."""
    import sys
    from pathlib import Path

    src = Path(__file__).resolve().parents[2] / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    from kb_version.api import router as knowledge_base_router
    from review_queue.api import router as review_router

    return review_router, knowledge_base_router


def _log_worker_exit(task: asyncio.Task[None]) -> None:
    if task.cancelled():
        return
    exc = task.exception()
    if exc is not None:
        logger.critical("worker_crashed", error_class=type(exc).__name__, status="failed")


def _log_annotation_recovery(task: asyncio.Task[int]) -> None:
    if task.cancelled():
        return
    exc = task.exception()
    if exc is not None:
        logger.error("annotation_startup_recovery_failed", error_class=type(exc).__name__)
    else:
        logger.info("annotation_startup_recovery_completed", recovered=task.result())


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Startup
    await init_db()
    redis = await init_redis()
    stop_event = asyncio.Event()
    worker_task = asyncio.create_task(
        run_worker(redis, stop_event), name="genomic-queue-worker"
    )
    worker_task.add_done_callback(_log_worker_exit)
    app.state.worker_task = worker_task

    # Annotation requests live in PostgreSQL independently of this process.
    # Resume PENDING/RUNNING requests in a thread so startup remains responsive.
    from app.api.annotations import recover_pending

    annotation_recovery_task = asyncio.create_task(
        asyncio.to_thread(recover_pending), name="annotation-startup-recovery"
    )
    annotation_recovery_task.add_done_callback(_log_annotation_recovery)
    app.state.annotation_recovery_task = annotation_recovery_task

    try:
        yield
    finally:
        # Shutdown: stop consuming, drain in-flight jobs, then close connections.
        stop_event.set()
        try:
            await asyncio.wait_for(worker_task, timeout=SHUTDOWN_GRACE_SECONDS + 5)
        except (TimeoutError, asyncio.CancelledError):
            logger.warning("worker_shutdown_timeout", status="cancelled", error_class="TimeoutError")
        try:
            await asyncio.wait_for(annotation_recovery_task, timeout=SHUTDOWN_GRACE_SECONDS + 5)
        except (TimeoutError, asyncio.CancelledError):
            logger.warning("annotation_recovery_shutdown_timeout", status="cancelled",
                           error_class="TimeoutError")
        except Exception as exc:
            logger.warning("annotation_recovery_shutdown_failed", error_class=type(exc).__name__)
        await close_redis()
        await engine.dispose()
        shutdown_telemetry()


def create_app() -> FastAPI:
    """Application factory."""
    configure_logging()
    setup_telemetry(settings.ENVIRONMENT, settings.OTEL_EXPORTER_OTLP_ENDPOINT)

    app = FastAPI(
        title="GenomIQ LIS API",
        version="1.0.0",
        description="API for genetic data interpretation",
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        lifespan=lifespan,
    )

    # Starlette makes the LAST added middleware the outermost. CORS goes last
    # so that 429 responses from the rate limiter also carry CORS headers.
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestObservabilityMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
            "Retry-After",
            "X-Request-ID",
        ],
    )

    app.include_router(router)
    review_router, knowledge_base_router = _review_router()
    from app.api.annotations import router as annotation_router
    app.include_router(annotation_router)
    app.include_router(review_router)
    app.include_router(knowledge_base_router)
    FastAPIInstrumentor.instrument_app(app)
    return app


app: FastAPI = create_app()
