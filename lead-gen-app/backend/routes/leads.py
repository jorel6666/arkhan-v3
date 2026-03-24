"""Lead management routes."""
from flask import Blueprint, request, jsonify
from models.database import db
from models.lead import Lead

leads_bp = Blueprint("leads", __name__)


@leads_bp.route("/leads", methods=["GET"])
def get_leads():
    """Get all leads with optional filtering."""
    category = request.args.get("category")
    area_code = request.args.get("area_code")
    service_type = request.args.get("service_type")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)

    query = Lead.query

    if category:
        query = query.filter_by(category=category)
    if area_code:
        query = query.filter_by(area_code=area_code)
    if service_type:
        query = query.filter_by(service_type=service_type)

    query = query.order_by(Lead.score.desc(), Lead.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify(
        {
            "leads": [lead.to_dict() for lead in pagination.items],
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
        }
    )


@leads_bp.route("/leads/<int:lead_id>", methods=["GET"])
def get_lead(lead_id):
    """Get a single lead by ID."""
    lead = Lead.query.get_or_404(lead_id)
    return jsonify(lead.to_dict())


@leads_bp.route("/leads/<int:lead_id>", methods=["PUT"])
def update_lead(lead_id):
    """Update a lead."""
    lead = Lead.query.get_or_404(lead_id)
    data = request.json

    for field in ["name", "address", "phone", "email", "score", "category", "verified", "notes"]:
        if field in data:
            setattr(lead, field, data[field])

    db.session.commit()
    return jsonify(lead.to_dict())


@leads_bp.route("/leads/<int:lead_id>", methods=["DELETE"])
def delete_lead(lead_id):
    """Delete a lead."""
    lead = Lead.query.get_or_404(lead_id)
    db.session.delete(lead)
    db.session.commit()
    return jsonify({"message": "Lead deleted"})


@leads_bp.route("/leads/export", methods=["GET"])
def export_leads():
    """Export leads as JSON."""
    category = request.args.get("category", "Green")
    leads = Lead.query.filter_by(category=category).order_by(Lead.score.desc()).all()
    return jsonify({"leads": [lead.to_dict() for lead in leads], "count": len(leads)})
