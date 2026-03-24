"""
Government Permits Scraper
===========================
Scrapes public government permit data for construction, solar, roofing etc.
Uses legal public APIs and open data portals.
"""
import os
import requests
from scrapers.base_scraper import BaseScraper


class GovernmentPermitScraper(BaseScraper):
    """Scrapes public government permit databases."""

    name = "Government Permits"

    def __init__(self):
        super().__init__()
        self.shovels_api_key = os.getenv("SHOVELS_API_KEY", "")
        self.base_url = "https://api.shovels.ai/v1"

    def scrape(self, area_code, service_type):
        """Scrape government permit data for an area code."""
        leads = []

        # Try Shovels API if key is available
        if self.shovels_api_key:
            leads.extend(self._scrape_shovels(area_code, service_type))

        # Try open data portals (free, no key needed)
        leads.extend(self._scrape_open_data(area_code, service_type))

        return leads

    def _scrape_shovels(self, area_code, service_type):
        """Query Shovels.ai API for permit data."""
        leads = []
        try:
            headers = {"Authorization": f"Bearer {self.shovels_api_key}"}
            params = {
                "zip_code": area_code,
                "type": self._map_service_type(service_type),
                "limit": 100,
            }
            response = requests.get(
                f"{self.base_url}/permits",
                headers=headers,
                params=params,
                timeout=30,
            )
            if response.status_code == 200:
                data = response.json()
                for permit in data.get("permits", []):
                    lead = {
                        "name": permit.get("owner_name", "Unknown"),
                        "address": permit.get("address", ""),
                        "phone": permit.get("phone", ""),
                        "email": permit.get("email", ""),
                        "source": "Shovels Permits",
                        "latitude": permit.get("latitude"),
                        "longitude": permit.get("longitude"),
                        "notes": (
                            f"Permit: {permit.get('type', '')} - "
                            f"{permit.get('description', '')}"
                        ),
                    }
                    leads.append(lead)
                    self.rate_limit()
            elif response.status_code == 401:
                print("[WARN] Shovels API key invalid or expired")
            elif response.status_code == 429:
                print("[WARN] Shovels API rate limit reached")
        except requests.RequestException as e:
            print(f"[WARN] Shovels API error: {e}")
        return leads

    def _scrape_open_data(self, area_code, service_type):
        """Scrape free open data portals for permit info."""
        leads = []
        # Socrata-powered open data portals (many US cities use this)
        portals = [
            {
                "name": "NYC Open Data",
                "url": "https://data.cityofnewyork.us/resource/ipu4-2vj7.json",
                "zip_field": "zip_code",
                "name_field": "owner_s_business_name",
                "address_field": "house__",
            },
            {
                "name": "LA Open Data",
                "url": "https://data.lacity.org/resource/yv23-pmwf.json",
                "zip_field": "zip_code",
                "name_field": "applicant_name",
                "address_field": "address",
            },
        ]

        for portal in portals:
            try:
                params = {
                    "$where": f"{portal['zip_field']} LIKE '%{area_code}%'",
                    "$limit": 50,
                }
                response = requests.get(portal["url"], params=params, timeout=15)
                if response.status_code == 200:
                    records = response.json()
                    for record in records:
                        lead = {
                            "name": self.clean_name(
                                record.get(portal["name_field"], "Unknown")
                            ),
                            "address": record.get(portal["address_field"], ""),
                            "phone": "",
                            "email": "",
                            "source": portal["name"],
                            "notes": f"Open data portal permit record",
                        }
                        leads.append(lead)
                self.rate_limit()
            except requests.RequestException:
                continue
        return leads

    def _map_service_type(self, service_type):
        """Map friendly service type to API type."""
        mapping = {
            "Solar": "solar",
            "Roofing": "roofing",
            "HVAC": "hvac",
            "Plumbing": "plumbing",
            "Electrical": "electrical",
            "Construction": "construction",
        }
        return mapping.get(service_type, "construction")
