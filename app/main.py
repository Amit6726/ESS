
from fastapi import FastAPI, HTTPException, Query

from app.services.ingestion import ingest_events
from app.services.event_sync import sync_events
from app.services.meeting_store import (
    refresh_meetings,
    get_all_meetings,
    get_meeting_by_id,
    get_all_conflicts,
    get_summary,
)

app = FastAPI(
    title="ESS",
    description="CRM and Calendar Event Reconciliation API",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "ESS is running",
    }


@app.get("/api/v1/ingestion")
def get_ingestion_summary():
    try:
        result = ingest_events()

        return {
            "message": "Data ingestion completed",
            "crm": {
                "total": result["crm"]["total"],
                "valid": result["crm"]["valid"],
                "invalid": result["crm"]["invalid"],
            },
            "calendar": {
                "total": result["calendar"]["total"],
                "valid": result["calendar"]["valid"],
                "invalid": result["calendar"]["invalid"],
            },
        }

    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/v1/sync")
def synchronize_events():
    try:
        result = refresh_meetings()
        return result

    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/v1/meetings")
def list_meetings(
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
):
    meetings = get_all_meetings()

    if status:
        meetings = [
            meeting for meeting in meetings
            if meeting["match_status"] == status
        ]

    if search:
        search_term = search.lower()

        meetings = [
            meeting for meeting in meetings
            if search_term in str(meeting).lower()
        ]

    return {
        "total": len(meetings),
        "meetings": meetings,
    }


@app.get("/api/v1/meetings/{meeting_id}")
def get_meeting_details(meeting_id: str):
    meeting = get_meeting_by_id(meeting_id)

    if meeting is None:
        raise HTTPException(
            status_code=404,
            detail="Meeting not found",
        )

    return meeting


@app.get("/api/v1/meetings/{meeting_id}/conflicts")
def get_meeting_conflicts(meeting_id: str):
    meeting = get_meeting_by_id(meeting_id)

    if meeting is None:
        raise HTTPException(
            status_code=404,
            detail="Meeting not found",
        )

    return {
        "meeting_id": meeting_id,
        "conflicts": meeting["conflicts"],
    }


@app.get("/api/v1/conflicts")
def list_conflicts():
    conflicts = get_all_conflicts()

    return {
        "total": len(conflicts),
        "conflicts": conflicts,
    }


@app.get("/api/v1/summary")
def dashboard_summary():
    return get_summary()
