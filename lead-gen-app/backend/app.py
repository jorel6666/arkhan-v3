"""
ARKHAN Lead Generation System - Backend
========================================
Flask + SocketIO backend for lead generation, scraping, and campaign management.
Uses SQLite for portability (no external DB dependency).
"""
import os
import json
import time
import threading
from datetime import datetime

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from dotenv import load_dotenv

from models.database import db, init_db
from models.lead import Lead
from models.campaign import Campaign
from routes.leads import leads_bp
from routes.campaigns import campaigns_bp
from routes.scraping import scraping_bp
from routes.chat import chat_bp
from services.scraping_orchestrator import ScrapingOrchestrator

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "arkhan-lead-gen-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "sqlite:///leads.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

CORS(app, resources={r"/api/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

db.init_app(app)

# Register blueprints
app.register_blueprint(leads_bp, url_prefix="/api")
app.register_blueprint(campaigns_bp, url_prefix="/api")
app.register_blueprint(scraping_bp, url_prefix="/api")
app.register_blueprint(chat_bp, url_prefix="/api")

# Store socketio instance for use in services
app.extensions["socketio"] = socketio

# Global scraping orchestrator
orchestrator = ScrapingOrchestrator()


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "timestamp": datetime.utcnow().isoformat()})


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Get real-time statistics."""
    with app.app_context():
        total = Lead.query.count()
        green = Lead.query.filter_by(category="Green").count()
        yellow = Lead.query.filter_by(category="Yellow").count()
        red = Lead.query.filter_by(category="Red").count()
        searching = Lead.query.filter(
            Lead.category.notin_(["Green", "Yellow", "Red"])
        ).count()
        campaigns_active = Campaign.query.filter_by(status="active").count()

        return jsonify(
            {
                "total_leads": total,
                "green": green,
                "yellow": yellow,
                "red": red,
                "searching": searching,
                "active_campaigns": campaigns_active,
                "scraping_active": orchestrator.is_running,
                "active_scrapers": orchestrator.active_count,
            }
        )


@socketio.on("connect")
def handle_connect():
    emit("notification", {"type": "info", "message": "Connected to ARKHAN Lead Gen"})


@socketio.on("message")
def handle_message(data):
    """Handle chat messages from the frontend."""
    if isinstance(data, str):
        message = data
    else:
        message = data.get("message", "")

    response = process_chat_command(message)
    emit("chat_response", {"message": response, "type": "bot"})


def process_chat_command(message):
    """Process natural language commands from chat."""
    msg = message.lower().strip()

    if msg.startswith("start"):
        parts = message.split()
        areas = []
        service_type = "Solar"
        for part in parts[1:]:
            if "," in part or part.isdigit():
                areas.extend(part.split(","))
            else:
                service_type = part

        if not areas:
            return "Usage: start <area_codes> <service_type>\nExample: start 305,212,415 Solar"

        # Start scraping in background
        threading.Thread(
            target=_run_scraping,
            args=(areas, service_type),
            daemon=True,
        ).start()

        return (
            f"Scraping initiated!\n"
            f"  Areas: {', '.join(areas)}\n"
            f"  Type: {service_type}\n"
            f"  Sources: Government Permits, Yelp, Google Places\n"
            f"  Progress updates will appear in real-time."
        )

    elif msg == "status":
        with app.app_context():
            total = Lead.query.count()
            green = Lead.query.filter_by(category="Green").count()
            yellow = Lead.query.filter_by(category="Yellow").count()
            red = Lead.query.filter_by(category="Red").count()
        return (
            f"Current Status:\n"
            f"  Total scraped: {total}\n"
            f"  Green: {green}\n"
            f"  Yellow: {yellow}\n"
            f"  Red: {red}\n"
            f"  Scrapers active: {orchestrator.active_count}\n"
            f"  Running: {orchestrator.is_running}"
        )

    elif msg == "stop":
        orchestrator.stop_all()
        return "All scrapers stopped."

    elif msg == "help":
        return (
            "Available Commands:\n"
            "  start <areas> <type> - Start scraping (e.g. start 305,212 Solar)\n"
            "  status              - View current stats\n"
            "  stop                - Stop all scrapers\n"
            "  help                - Show this help"
        )

    else:
        return (
            f'Command not recognized: "{message}"\n'
            "Type 'help' for available commands."
        )


def _run_scraping(areas, service_type):
    """Run scraping in background thread."""
    with app.app_context():
        orchestrator.run(
            areas=areas,
            service_type=service_type,
            db_session=db.session,
            socketio=socketio,
        )


def create_app():
    """Factory function for creating the app."""
    with app.app_context():
        init_db(app)
    return app


if __name__ == "__main__":
    create_app()
    print("=" * 50)
    print("  ARKHAN Lead Generation System")
    print("  Backend running on http://localhost:5000")
    print("=" * 50)
    socketio.run(app, host="0.0.0.0", port=5000, debug=True, allow_unsafe_werkzeug=True)
