import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    API_BASE_URL: str = os.getenv("DEALKING_API_URL", "http://127.0.0.1:8000")
    SCAN_INTERVAL_MINUTES: int = int(os.getenv("SCAN_INTERVAL_MINUTES", "10"))
    REQUEST_TIMEOUT_SECONDS: int = 30
    MAX_RETRIES: int = 3
    SOURCE: str = "olx"
    CATEGORY: str = "desktop_computers"
    MAX_LISTINGS_PER_SCAN: int = int(os.getenv("MAX_LISTINGS_PER_SCAN", "100"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
