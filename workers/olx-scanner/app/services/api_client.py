
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class DealKingAPIClient:

    def __init__(self):
        self.base_url = settings.API_BASE_URL.rstrip("/")
        self.timeout = settings.REQUEST_TIMEOUT_SECONDS

    async def observe_listing(self, listing: dict) -> dict:
        url = f"{self.base_url}/listings/observe"

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:
            response = await client.post(url, json=listing)

        if response.status_code == 200:
            logger.info(
                "Listing observed: %s",
                listing.get("external_id"),
            )
            return {
                "status": "observed",
                "listing": response.json(),
            }

        response.raise_for_status()

        return {"status": "failed"}


api_client = DealKingAPIClient()
