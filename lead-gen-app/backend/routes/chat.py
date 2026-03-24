"""Chat route for REST-based chat (alternative to WebSocket)."""
from flask import Blueprint, request, jsonify
from models.database import db
from models.lead import Lead

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/chat", methods=["POST"])
def chat():
    """Process a chat message and return a response."""
    data = request.json or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"response": "Please enter a message.", "type": "error"})

    msg = message.lower()

    if msg == "status":
        total = Lead.query.count()
        green = Lead.query.filter_by(category="Green").count()
        yellow = Lead.query.filter_by(category="Yellow").count()
        red = Lead.query.filter_by(category="Red").count()
        return jsonify(
            {
                "response": (
                    f"Total scraped: {total}\n"
                    f"Green: {green} | Yellow: {yellow} | Red: {red}"
                ),
                "type": "stats",
            }
        )

    elif msg == "help":
        return jsonify(
            {
                "response": (
                    "Commands:\n"
                    "  start <areas> <type> - Start scraping\n"
                    "  status - View stats\n"
                    "  stop - Stop scrapers\n"
                    "  help - Show help"
                ),
                "type": "info",
            }
        )

    return jsonify(
        {"response": f'Unknown command: "{message}". Type "help" for commands.', "type": "error"}
    )
