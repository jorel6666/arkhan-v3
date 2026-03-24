"""Base scraper class that all scrapers inherit from."""
import os
import time
import random


class BaseScraper:
    """Base class for all scrapers with common utilities."""

    name = "base"

    def __init__(self):
        self.rate_limit_delay = float(os.getenv("SCRAPER_RATE_LIMIT", "1.0"))

    def scrape(self, area_code, service_type):
        """Override this method in subclasses."""
        raise NotImplementedError("Subclasses must implement scrape()")

    def rate_limit(self):
        """Apply rate limiting between requests."""
        delay = self.rate_limit_delay + random.uniform(0.5, 1.5)
        time.sleep(delay)

    def clean_phone(self, phone):
        """Normalize phone number format."""
        if not phone:
            return ""
        digits = "".join(c for c in phone if c.isdigit())
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits[0] == "1":
            return f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        return phone

    def clean_name(self, name):
        """Clean and normalize a name."""
        if not name:
            return "Unknown"
        return " ".join(name.strip().split())
