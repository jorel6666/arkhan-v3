"""
Lead Classification Service
============================
Classifies leads into Green/Yellow/Red/Searching based on multiple factors.

Score ranges:
  Green (75-100): Ready to buy - immediate contact
  Yellow (50-74): High interest - follow up in 3 days
  Red (25-49): Browsing - nurturing campaign
  Searching (0-24): Just looking - add to database
"""


def classify_lead(lead_data):
    """
    Classify a lead based on available data.

    Returns (score, category) tuple.
    """
    score = 0

    # Factor 1: Has phone number (+20 points)
    if lead_data.get("phone"):
        score += 20

    # Factor 2: Has email (+10 points)
    if lead_data.get("email"):
        score += 10

    # Factor 3: Has address (+10 points)
    if lead_data.get("address"):
        score += 10

    # Factor 4: Source reliability
    source = lead_data.get("source", "").lower()
    if "permit" in source or "government" in source:
        score += 25  # Government permits = high intent
    elif "yelp" in source or "review" in source:
        score += 15  # Reviews indicate active searching
    elif "google" in source or "places" in source:
        score += 10  # Google Places = general presence
    else:
        score += 5

    # Factor 5: Has intent signals
    notes = lead_data.get("notes", "").lower()
    intent_keywords = [
        "permit", "construction", "renovation", "repair",
        "install", "replace", "upgrade", "estimate", "quote",
    ]
    for keyword in intent_keywords:
        if keyword in notes:
            score += 5
            break

    # Factor 6: Has coordinates (better data quality)
    if lead_data.get("latitude") and lead_data.get("longitude"):
        score += 5

    # Factor 7: Name quality
    name = lead_data.get("name", "")
    if name and name != "Unknown" and len(name) > 3:
        score += 5

    # Cap at 100
    score = min(score, 100)

    # Categorize
    if score >= 75:
        category = "Green"
    elif score >= 50:
        category = "Yellow"
    elif score >= 25:
        category = "Red"
    else:
        category = "Searching"

    return score, category
