import asyncio
import structlog
from app.connectors.models import get_due_connectors
from app.connectors.runner import run_connector

log = structlog.get_logger(__name__)


async def connector_scheduler_loop() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            configs = await get_due_connectors()
            for config in configs:
                log.info("scheduling connector", connector_id=config.id, type=config.connector_type)
                asyncio.create_task(run_connector(config))
        except Exception:
            log.exception("scheduler iteration failed")
