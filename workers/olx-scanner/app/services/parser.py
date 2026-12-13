from datetime import datetime, timezone
from urllib.parse import urlparse

from app.services.discovery import discovery


class OLXListingParser:

    def parse(self, raw_listing: dict) -> dict | None:
        """
        Converts raw listing data into DealKing API format.
        """

        external_id = str(raw_listing.get("external_id", "")).strip()
        title = str(raw_listing.get("title", "")).strip()
        url = str(raw_listing.get("url", "")).strip()

        if not external_id or not title or not url:
            return None

        normalized_url = discovery.normalize_listing_url(url)

        if not normalized_url:
            return None

        price = raw_listing.get("price")

        if price is not None:
            try:
                price = float(price)
                if price < 0:
                    return None
            except (TypeError, ValueError):
                return None

        return {
            "source": "olx",
            "external_id": external_id,
            "url": normalized_url,
            "title": title,
            "description": raw_listing.get("description"),
            "category": raw_listing.get("category"),
            "price": price,
            "currency": "EUR",
            "location": raw_listing.get("location"),
            "published_at": raw_listing.get("published_at"),
        }


parser = OLXListingParser()
