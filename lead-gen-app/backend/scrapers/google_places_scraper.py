"""
Google Places Scraper
======================
Searches Google Places API for businesses by area code and service type.
Requires GOOGLE_PLACES_API_KEY environment variable.
"""
import os
import requests
from scrapers.base_scraper import BaseScraper


class GooglePlacesScraper(BaseScraper):
    """Scrapes Google Places API for business leads."""

    name = "Google Places"

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("GOOGLE_PLACES_API_KEY", "")
        self.base_url = "https://maps.googleapis.com/maps/api/place"

    def scrape(self, area_code, service_type):
        """Search Google Places for businesses in an area."""
        if not self.api_key:
            print("[INFO] Google Places API key not configured. Skipping Google Places scraper.")
            return []

        leads = []
        query = f"{service_type} services near {area_code}"

        try:
            params = {
                "query": query,
                "key": self.api_key,
            }
            response = requests.get(
                f"{self.base_url}/textsearch/json",
                params=params,
                timeout=15,
            )
            if response.status_code == 200:
                data = response.json()
                for place in data.get("results", []):
                    location = place.get("geometry", {}).get("location", {})
                    lead = {
                        "name": self.clean_name(place.get("name", "")),
                        "address": place.get("formatted_address", ""),
                        "phone": "",
                        "email": "",
                        "source": "Google Places",
                        "latitude": location.get("lat"),
                        "longitude": location.get("lng"),
                        "notes": (
                            f"Rating: {place.get('rating', 'N/A')} | "
                            f"User ratings: {place.get('user_ratings_total', 0)}"
                        ),
                    }

                    # Try to get phone from details endpoint
                    place_id = place.get("place_id")
                    if place_id:
                        details = self._get_place_details(place_id)
                        if details:
                            lead["phone"] = self.clean_phone(
                                details.get("formatted_phone_number", "")
                            )
                            lead["email"] = ""  # Google doesn't provide email

                    leads.append(lead)
                    self.rate_limit()
        except requests.RequestException as e:
            print(f"[WARN] Google Places API error: {e}")

        return leads

    def _get_place_details(self, place_id):
        """Get detailed info for a place."""
        try:
            params = {
                "place_id": place_id,
                "fields": "formatted_phone_number,website",
                "key": self.api_key,
            }
            response = requests.get(
                f"{self.base_url}/details/json",
                params=params,
                timeout=10,
            )
            if response.status_code == 200:
                return response.json().get("result", {})
        except requests.RequestException:
            pass
        return {}
