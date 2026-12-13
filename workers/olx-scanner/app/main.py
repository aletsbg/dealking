
import asyncio
import logging

from app.config import settings
from app.services.scanner import scanner


logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


async def run_scanner():
    logger.info("DealKing OLX Scanner started")

    # TODO: Connect an authorized listing discovery source here.
    raw_listings = []

    if not raw_listings:
        logger.info("No listings received from discovery source")

    stats = await scanner.process_listings(raw_listings)

    logger.info("Scanner finished: %s", stats)


if __name__ == "__main__":
    asyncio.run(run_scanner())
