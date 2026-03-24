"""Campaign management routes."""
from flask import Blueprint, request, jsonify
from models.database import db
from models.campaign import Campaign
from models.lead import Lead

campaigns_bp = Blueprint("campaigns", __name__)


@campaigns_bp.route("/campaigns", methods=["GET"])
def get_campaigns():
    """Get all campaigns."""
    campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
    return jsonify({"campaigns": [c.to_dict() for c in campaigns]})


@campaigns_bp.route("/campaigns", methods=["POST"])
def create_campaign():
    """Create a new campaign."""
    data = request.json
    campaign = Campaign(
        name=data.get("name", "New Campaign"),
        area_codes=data.get("area_codes", ""),
        service_type=data.get("service_type", "Solar"),
        target_leads=data.get("target_leads", 1000),
    )
    db.session.add(campaign)
    db.session.commit()
    return jsonify(campaign.to_dict()), 201


@campaigns_bp.route("/campaigns/<int:campaign_id>", methods=["GET"])
def get_campaign(campaign_id):
    """Get a single campaign."""
    campaign = Campaign.query.get_or_404(campaign_id)
    return jsonify(campaign.to_dict())


@campaigns_bp.route("/campaigns/<int:campaign_id>", methods=["PUT"])
def update_campaign(campaign_id):
    """Update a campaign."""
    campaign = Campaign.query.get_or_404(campaign_id)
    data = request.json

    for field in ["name", "area_codes", "service_type", "status", "target_leads"]:
        if field in data:
            setattr(campaign, field, data[field])

    db.session.commit()
    return jsonify(campaign.to_dict())


@campaigns_bp.route("/campaigns/<int:campaign_id>", methods=["DELETE"])
def delete_campaign(campaign_id):
    """Delete a campaign."""
    campaign = Campaign.query.get_or_404(campaign_id)
    db.session.delete(campaign)
    db.session.commit()
    return jsonify({"message": "Campaign deleted"})
