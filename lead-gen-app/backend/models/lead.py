"""Lead model for storing scraped leads."""
from datetime import datetime

from models.database import db


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    address = db.Column(db.String(500))
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))
    score = db.Column(db.Integer, default=0)
    category = db.Column(db.String(20), default="Searching")  # Green/Yellow/Red/Searching
    source = db.Column(db.String(100))  # Which scraper found this lead
    area_code = db.Column(db.String(10))
    service_type = db.Column(db.String(50))  # Solar/Roofing/HVAC etc
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    verified = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "address": self.address,
            "phone": self.phone,
            "email": self.email,
            "score": self.score,
            "category": self.category,
            "source": self.source,
            "area_code": self.area_code,
            "service_type": self.service_type,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "verified": self.verified,
            "notes": self.notes,
            "campaign_id": self.campaign_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
