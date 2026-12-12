import asyncio
import logging

from app.services.scanner import scanner

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


async def run_scanner():
    logger.info("DealKing OLX Scanner started")

    # Actual source discovery will be connected here.
    raw_listings = []

    if not raw_listings:
        logger.info("No listings received from discovery source")

    stats = await scanner.process_listings(raw_listings)

    logger.info("Scanner finished: %s", stats)


if __name__ == "__main__":
    asyncio.run(run_scanner())
