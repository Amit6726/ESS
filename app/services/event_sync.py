
from app.services.ingestion import ingest_events
from app.services.normalization import normalize_event
from app.services.reconciliation import reconcile_events
from app.services.conflict_detection import (
    detect_conflicts,
    build_provenance,
)


def convert_to_dict(record):
    """
    Convert a Pydantic model or dictionary into a dictionary.
    """

    if isinstance(record, dict):
        return record

    if hasattr(record, "model_dump"):
        return record.model_dump()

    raise TypeError(
        f"Unsupported record type: {type(record).__name__}"
    )


def sync_events():
    """
    Execute the complete CRM and Calendar synchronization workflow.
    """

    # 1. Ingest and validate source records
    ingestion_result = ingest_events()

    # 2. Convert records into dictionaries
    crm_records = [
        convert_to_dict(record)
        for record in ingestion_result["crm"]["valid_records"]
    ]

    calendar_records = [
        convert_to_dict(record)
        for record in ingestion_result["calendar"]["valid_records"]
    ]

    # 3. Normalize CRM records
    normalized_crm = [
        normalize_event(record, "CRM")
        for record in crm_records
    ]

    # 4. Normalize Calendar records
    normalized_calendar = [
        normalize_event(record, "CALENDAR")
        for record in calendar_records
    ]

    # 5. Collect normalization warnings
    normalization_warnings = []

    for record in normalized_crm + normalized_calendar:
        if record["warnings"]:
            normalization_warnings.append({
                "source": record["source"],
                "source_id": record["source_id"],
                "warnings": record["warnings"],
            })

    # 6. Reconcile CRM and Calendar records
    reconciliation_result = reconcile_events(
        normalized_crm,
        normalized_calendar,
    )

    # 7. Detect conflicts and build provenance
    enriched_matches = []

    for match in reconciliation_result["matches"]:
        crm = match["crm"]
        calendar = match["calendar"]

        enriched_matches.append({
            **match,
            "conflicts": detect_conflicts(crm, calendar),
            "provenance": build_provenance(crm, calendar),
        })

    # 8. Build final synchronization response
    return {
        "message": "Event synchronization completed",

        "ingestion": {
            "crm": {
                "total": ingestion_result["crm"]["total"],
                "valid": ingestion_result["crm"]["valid"],
                "invalid": ingestion_result["crm"]["invalid"],
            },
            "calendar": {
                "total": ingestion_result["calendar"]["total"],
                "valid": ingestion_result["calendar"]["valid"],
                "invalid": ingestion_result["calendar"]["invalid"],
            },
        },

        "reconciliation": {
            **reconciliation_result,
            "matches": enriched_matches,
        },

        "normalization_warnings": normalization_warnings,
    }
