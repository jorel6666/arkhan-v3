"""Scraping control routes."""
import threading

from flask import Blueprint, request, jsonify, current_app
from models.database import db
from services.scraping_orchestrator import ScrapingOrchestrator

scraping_bp = Blueprint("scraping", __name__)

# Shared orchestrator instance
_orchestrator = ScrapingOrchestrator()


@scraping_bp.route("/scraping/start", methods=["POST"])
def start_scraping():
    """Start a scraping session."""
    data = request.json or {}
    area_codes = data.get("area_codes", [])
    service_type = data.get("service_type", "Solar")

    if isinstance(area_codes, str):
        area_codes = [a.strip() for a in area_codes.split(",") if a.strip()]

    if not area_codes:
        return jsonify({"error": "No area codes provided"}), 400

    socketio = current_app.extensions.get("socketio")
    app = current_app._get_current_object()

    def run_in_thread():
        with app.app_context():
            _orchestrator.run(
                areas=area_codes,
                service_type=service_type,
                db_session=db.session,
                socketio=socketio,
            )

    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()

    return jsonify(
        {
            "message": "Scraping started",
            "area_codes": area_codes,
            "service_type": service_type,
        }
    )


@scraping_bp.route("/scraping/stop", methods=["POST"])
def stop_scraping():
    """Stop all active scrapers."""
    _orchestrator.stop_all()
    return jsonify({"message": "All scrapers stopped"})


@scraping_bp.route("/scraping/status", methods=["GET"])
def scraping_status():
    """Get current scraping status."""
    return jsonify(
        {
            "is_running": _orchestrator.is_running,
            "active_scrapers": _orchestrator.active_count,
        }
    )
