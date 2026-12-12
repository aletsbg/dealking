import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class DealKingAPIClient:

    def __init__(self):
        self.base_url = settings.API_BASE_URL.rstrip("/")
        self.timeout = settings.REQUEST_TIMEOUT_SECONDS

    async def create_listing(self, listing: dict) -> dict:
        url = f"{self.base_url}/listings/"

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:
            response = await client.post(url, json=listing)

        if response.status_code == 201:
            logger.info(
                "Listing saved: %s",
                listing.get("external_id")
            )
            return {
                "status": "saved",
                "listing": response.json(),
            }

        if response.status_code == 409:
            logger.info(
                "Duplicate listing: %s",
                listing.get("external_id")
            )
            return {"status": "duplicate"}

        response.raise_for_status()

        return {"status": "failed"}


api_client = DealKingAPIClient()
