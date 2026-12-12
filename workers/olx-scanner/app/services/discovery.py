import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class OLXDiscovery:

    def __init__(self):
        self.base_url = "https://www.olx.bg"

    def validate_listing_url(self, url: str) -> bool:
        """
        Checks whether a URL belongs to OLX Bulgaria.
        """
        try:
            parsed = urlparse(url)

            return (
                parsed.scheme == "https"
                and parsed.hostname in {
                    "olx.bg",
                    "www.olx.bg",
                }
            )

        except (ValueError, TypeError):
            return False

    def normalize_listing_url(self, url: str) -> str | None:
        """
        Returns a normalized OLX listing URL.
        """
        if not self.validate_listing_url(url):
            logger.warning("Rejected external URL")
            return None

        parsed = urlparse(url)

        return f"https://www.olx.bg{parsed.path}"


discovery = OLXDiscovery()
