"""
Scraping Orchestrator
=====================
Manages multiple scrapers running in parallel with error recovery.
"""
import time
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from models.lead import Lead
from scrapers.government_permits import GovernmentPermitScraper
from scrapers.yelp_scraper import YelpScraper
from scrapers.google_places_scraper import GooglePlacesScraper
from services.lead_classifier import classify_lead


class ScrapingOrchestrator:
    """Orchestrates multiple scrapers running in parallel."""

    def __init__(self, max_workers=10):
        self.max_workers = max_workers
        self.is_running = False
        self.active_count = 0
        self._stop_event = threading.Event()

    def stop_all(self):
        """Signal all scrapers to stop."""
        self._stop_event.set()
        self.is_running = False

    def run(self, areas, service_type, db_session, socketio=None):
        """Run all scrapers for given areas and service type."""
        self.is_running = True
        self._stop_event.clear()
        self.active_count = 0

        scrapers = [
            GovernmentPermitScraper(),
            YelpScraper(),
            GooglePlacesScraper(),
        ]

        tasks = []
        for area in areas:
            area = area.strip()
            if not area:
                continue
            for scraper in scrapers:
                tasks.append((scraper, area, service_type))

        if socketio:
            socketio.emit(
                "notification",
                {
                    "type": "success",
                    "message": (
                        f"Scraping started - {len(tasks)} tasks "
                        f"({len(areas)} areas x {len(scrapers)} sources)"
                    ),
                },
            )

        total_leads = 0

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            for scraper, area, stype in tasks:
                if self._stop_event.is_set():
                    break
                future = executor.submit(
                    self._run_single_scraper, scraper, area, stype
                )
                futures[future] = (scraper.name, area)
                self.active_count += 1

            for future in as_completed(futures):
                scraper_name, area = futures[future]
                self.active_count -= 1
                try:
                    leads_data = future.result()
                    if leads_data:
                        saved = self._save_leads(
                            leads_data, area, service_type, scraper_name, db_session
                        )
                        total_leads += saved
                        if socketio:
                            socketio.emit(
                                "scraping_update",
                                {
                                    "source": scraper_name,
                                    "area": area,
                                    "count": saved,
                                    "total": total_leads,
                                },
                            )
                            # Emit the latest leads
                            for lead_data in leads_data[:3]:
                                socketio.emit("new_lead", lead_data)

                except Exception as e:
                    print(f"[ERROR] Scraper {scraper_name} area {area}: {e}")
                    traceback.print_exc()
                    if socketio:
                        socketio.emit(
                            "notification",
                            {
                                "type": "warning",
                                "message": f"Scraper {scraper_name} failed for area {area}: {str(e)[:100]}",
                            },
                        )

        self.is_running = False
        if socketio:
            socketio.emit(
                "notification",
                {
                    "type": "success",
                    "message": f"Scraping complete! Total leads found: {total_leads}",
                },
            )

    def _run_single_scraper(self, scraper, area, service_type):
        """Run a single scraper with error handling."""
        if self._stop_event.is_set():
            return []
        try:
            return scraper.scrape(area_code=area, service_type=service_type)
        except Exception as e:
            print(f"[ERROR] {scraper.name} failed for {area}: {e}")
            return []

    def _save_leads(self, leads_data, area_code, service_type, source, db_session):
        """Save scraped leads to database with classification."""
        saved_count = 0
        for lead_data in leads_data:
            try:
                # Classify the lead
                score, category = classify_lead(lead_data)

                lead = Lead(
                    name=lead_data.get("name", "Unknown"),
                    address=lead_data.get("address", ""),
                    phone=lead_data.get("phone", ""),
                    email=lead_data.get("email", ""),
                    score=score,
                    category=category,
                    source=source,
                    area_code=area_code,
                    service_type=service_type,
                    latitude=lead_data.get("latitude"),
                    longitude=lead_data.get("longitude"),
                    notes=lead_data.get("notes", ""),
                )
                db_session.add(lead)
                saved_count += 1
            except Exception as e:
                print(f"[WARN] Error saving lead: {e}")
                continue

        try:
            db_session.commit()
        except Exception as e:
            print(f"[ERROR] DB commit failed: {e}")
            db_session.rollback()
            saved_count = 0

        return saved_count
