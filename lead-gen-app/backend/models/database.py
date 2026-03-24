"""Database initialization and setup."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    """Initialize the database, creating tables if they don't exist."""
    with app.app_context():
        db.create_all()
