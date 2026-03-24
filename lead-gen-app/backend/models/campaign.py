"""Campaign model for managing lead generation campaigns."""
from datetime import datetime

from models.database import db


class Campaign(db.Model):
    __tablename__ = "campaigns"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    area_codes = db.Column(db.String(500))  # Comma-separated area codes
    service_type = db.Column(db.String(50), default="Solar")
    status = db.Column(db.String(20), default="created")  # created/active/paused/completed
    target_leads = db.Column(db.Integer, default=1000)
    leads_found = db.Column(db.Integer, default=0)
    green_leads = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    leads = db.relationship("Lead", backref="campaign", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "area_codes": self.area_codes,
            "service_type": self.service_type,
            "status": self.status,
            "target_leads": self.target_leads,
            "leads_found": self.leads_found,
            "green_leads": self.green_leads,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
