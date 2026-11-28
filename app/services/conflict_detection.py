
from app.services.normalization import normalize_key


def values_are_different(field, crm_value, calendar_value):
    if crm_value is None or calendar_value is None:
        return False

    crm_normalized = normalize_key(crm_value)
    calendar_normalized = normalize_key(calendar_value)

    if crm_normalized == calendar_normalized:
        return False

    if field == "location":
        prefixes = ("hq ", "office ", "main ")

        for prefix in prefixes:
            crm_normalized = crm_normalized.removeprefix(prefix)
            calendar_normalized = calendar_normalized.removeprefix(prefix)

        return crm_normalized != calendar_normalized

    return True


def detect_conflicts(crm, calendar):
    conflicts = []

    fields = {
        "title": (crm.get("title"), calendar.get("title")),
        "meeting_time": (
            crm.get("meeting_time"),
            calendar.get("meeting_time"),
        ),
        "location": (
            crm.get("location"),
            calendar.get("location"),
        ),
        "status": (
            crm.get("status"),
            calendar.get("status"),
        ),
    }

    for field, (crm_value, calendar_value) in fields.items():
        if values_are_different(field, crm_value, calendar_value):
            conflicts.append({
                "field": field,
                "crm_value": crm_value,
                "calendar_value": calendar_value,
                "resolution": "unresolved",
                "resolved_value": None,
            })

    return conflicts


def build_provenance(crm=None, calendar=None):
    provenance = {}

    fields = [
        "title",
        "client_name",
        "client_company",
        "meeting_date",
        "meeting_time",
        "end_time",
        "location",
        "status",
        "relationship_owner",
        "meeting_type",
        "attendees",
        "organizer",
    ]

    for field in fields:
        values = {}

        if crm and crm.get(field) is not None:
            values["CRM"] = crm[field]

        if calendar and calendar.get(field) is not None:
            values["CALENDAR"] = calendar[field]

        provenance[field] = {
            "values": values,
            "selected_source": (
                "CRM" if values.get("CRM") is not None
                else "CALENDAR" if values.get("CALENDAR") is not None
                else None
            ),
        }

    return provenance
