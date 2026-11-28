
from app.services.event_sync import sync_events

_sync_result = None


def refresh_meetings():
    global _sync_result
    _sync_result = sync_events()
    return _sync_result


def get_sync_result():
    return _sync_result


def get_all_meetings():
    if _sync_result is None:
        return []

    reconciliation = _sync_result["reconciliation"]
    meetings = []

    for match in reconciliation["matches"]:
        meetings.append({
            "id": match["crm"]["source_id"],
            "match_status": match["match_status"],
            "confidence": match["confidence"],
            "crm": match["crm"],
            "calendar": match["calendar"],
            "conflicts": match["conflicts"],
            "provenance": match["provenance"],
        })

    for record in reconciliation["unmatched_crm"]:
        meetings.append({
            "id": record["source_id"],
            "match_status": "unmatched_crm",
            "confidence": 0,
            "crm": record,
            "calendar": None,
            "conflicts": [],
            "provenance": {},
        })

    for record in reconciliation["unmatched_calendar"]:
        meetings.append({
            "id": record["source_id"],
            "match_status": "unmatched_calendar",
            "confidence": 0,
            "crm": None,
            "calendar": record,
            "conflicts": [],
            "provenance": {},
        })

    return meetings


def get_meeting_by_id(meeting_id):
    for meeting in get_all_meetings():
        if meeting["id"] == meeting_id:
            return meeting

    return None


def get_all_conflicts():
    conflicts = []

    for meeting in get_all_meetings():
        for conflict in meeting["conflicts"]:
            conflicts.append({
                "meeting_id": meeting["id"],
                **conflict,
            })

    return conflicts


def get_summary():
    if _sync_result is None:
        return {
            "total_crm": 0,
            "total_calendar": 0,
            "matched": 0,
            "unmatched_crm": 0,
            "unmatched_calendar": 0,
            "conflicts": 0,
            "needs_review": 0,
        }

    reconciliation = _sync_result["reconciliation"]

    return {
        "total_crm": _sync_result["ingestion"]["crm"]["valid"],
        "total_calendar": _sync_result["ingestion"]["calendar"]["valid"],
        "matched": len(reconciliation["matches"]),
        "unmatched_crm": len(reconciliation["unmatched_crm"]),
        "unmatched_calendar": len(reconciliation["unmatched_calendar"]),
        "conflicts": len(get_all_conflicts()),
        "needs_review": len(reconciliation["review_candidates"]),
    }
