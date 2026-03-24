"""
Yelp Scraper
=============
Searches Yelp Fusion API for businesses by area code and service type.
Requires YELP_API_KEY environment variable.
"""
import os
import requests
from scrapers.base_scraper import BaseScraper


class YelpScraper(BaseScraper):
    """Scrapes Yelp Fusion API for business leads."""

    name = "Yelp"

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("YELP_API_KEY", "")
        self.base_url = "https://api.yelp.com/v3/businesses/search"

    def scrape(self, area_code, service_type):
        """Search Yelp for businesses in an area."""
        if not self.api_key:
            print("[INFO] Yelp API key not configured. Skipping Yelp scraper.")
            return []

        leads = []
        categories = self._get_categories(service_type)

        for category in categories:
            try:
                headers = {"Authorization": f"Bearer {self.api_key}"}
                params = {
                    "location": area_code,
                    "categories": category,
                    "limit": 50,
                    "sort_by": "rating",
                }
                response = requests.get(
                    self.base_url,
                    headers=headers,
                    params=params,
                    timeout=15,
                )
                if response.status_code == 200:
                    data = response.json()
                    for biz in data.get("businesses", []):
                        location = biz.get("location", {})
                        coords = biz.get("coordinates", {})
                        lead = {
                            "name": self.clean_name(biz.get("name", "")),
                            "address": ", ".join(
                                filter(None, location.get("display_address", []))
                            ),
                            "phone": self.clean_phone(biz.get("phone", "")),
                            "email": "",
                            "source": "Yelp",
                            "latitude": coords.get("latitude"),
                            "longitude": coords.get("longitude"),
                            "notes": (
                                f"Rating: {biz.get('rating', 'N/A')} | "
                                f"Reviews: {biz.get('review_count', 0)} | "
                                f"Category: {category}"
                            ),
                        }
                        leads.append(lead)
                elif response.status_code == 429:
                    print("[WARN] Yelp API rate limit reached")
                    break
                self.rate_limit()
            except requests.RequestException as e:
                print(f"[WARN] Yelp API error: {e}")
                continue

        return leads

    def _get_categories(self, service_type):
        """Map service type to Yelp categories."""
        mapping = {
            "Solar": ["solarpanels", "solarinstallation"],
            "Roofing": ["roofing"],
            "HVAC": ["heating", "hvac"],
            "Plumbing": ["plumbing"],
            "Electrical": ["electricians"],
            "Construction": ["contractors", "generalcontractors"],
            "Landscaping": ["landscaping"],
        }
        return mapping.get(service_type, ["contractors"])
