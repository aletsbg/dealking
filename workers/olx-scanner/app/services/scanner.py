
import logging

from app.config import settings
from app.services.api_client import api_client
from app.services.parser import parser

logger = logging.getLogger(__name__)


class OLXScanner:
    async def process_listings(self, raw_listings: list[dict]) -> dict:
        raw_listings = raw_listings[:settings.MAX_LISTINGS_PER_SCAN]

        stats = {
            "discovered": len(raw_listings),
            "valid": 0,
            "observed": 0,
            "failed": 0,
        }

        for raw_listing in raw_listings:
            try:
                listing = parser.parse(raw_listing)

                if listing is None:
                    stats["failed"] += 1
                    continue

                stats["valid"] += 1

                result = await api_client.observe_listing(listing)

                if result["status"] == "observed":
                    stats["observed"] += 1
                else:
                    stats["failed"] += 1

            except Exception:
                logger.exception(
                    "Failed to process listing: %s",
                    raw_listing.get("external_id"),
                )
                stats["failed"] += 1

        logger.info("Scanner results: %s", stats)
        return stats


scanner = OLXScanner()
