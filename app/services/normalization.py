import re
from datetime import datetime, date, time
from typing import Any


def normalize_text(value: Any) -> str | None:
    """Normalize text by trimming and removing extra spaces."""

    if value is None:
        return None

    if not isinstance(value, str):
        return str(value).strip()

    value = re.sub(r"\s+", " ", value.strip())

    return value if value else None


def normalize_email(value: Any) -> str | None:
    """Normalize email addresses."""

    if not value:
        return None

    email = normalize_text(value)

    if not email:
        return None

    email = email.lower()

    # Detect malformed email addresses.
    if "[at]" in email:
        return email

    email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"

    if not re.match(email_pattern, email):
        return email

    return email


def normalize_date(value: Any) -> dict:
    """
    Normalize supported date formats.
    Preserve invalid original values through warnings.
    """

    if not value:
        return {
            "value": None,
            "warning": "Meeting date is missing"
        }

    supported_formats = [
        "%Y-%m-%d",
        "%m-%d/%Y",
        "%m-%d-%Y",
        "%m/%d/%Y",
        "%d-%m-%Y"
    ]

    for date_format in supported_formats:
        try:
            parsed_date = datetime.strptime(
                value.strip(),
                date_format
            )

            return {
                "value": parsed_date.strftime("%Y-%m-%d"),
                "warning": None
            }

        except ValueError:
            continue

    return {
        "value": None,
        "warning": f"Unsupported date format: {value}"
    }


def normalize_time(value: Any) -> dict:
    """Normalize time values to HH:MM format."""

    if not value:
        return {
            "value": None,
            "warning": "Meeting time is missing"
        }

    supported_formats = [
        "%H:%M",
        "%H:%M:%S",
        "%I:%M %p"
    ]

    for time_format in supported_formats:
        try:
            parsed_time = datetime.strptime(
                value.strip(),
                time_format
            )

            return {
                "value": parsed_time.strftime("%H:%M"),
                "warning": None
            }

        except ValueError:
            continue

    return {
        "value": None,
        "warning": f"Invalid time format: {value}"
    }

def normalize_key(value):
    """
    Normalize text for matching and comparison.
    """
    if value is None:
        return ""

    value = normalize_text(value)

    if not value:
        return ""

    value = value.lower()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()

def normalize_event(event: dict, source: str) -> dict:
    """
    Normalize CRM or Calendar event.

    Returns normalized event with original values and warnings.
    """

    warnings = []

    if source.upper() == "CRM":

        date_result = normalize_date(
            event.get("meeting_date")
        )

        time_result = normalize_time(
            event.get("meeting_time")
        )

        normalized = {
            "source": "CRM",
            "source_id": event.get("crm_id"),
            "title": normalize_text(event.get("subject")),
            "client_name": normalize_text(event.get("client_name")),
            "client_company": normalize_text(event.get("client_company")),
            "relationship_owner": normalize_text(
                event.get("relationship_owner")
            ),
            "meeting_date": date_result["value"],
            "meeting_time": time_result["value"],
            "location": normalize_text(event.get("location")),
            "status": normalize_text(event.get("status")),
            "original_data": event
        }

        if date_result["warning"]:
            warnings.append(date_result["warning"])

        if time_result["warning"]:
            warnings.append(time_result["warning"])

    elif source.upper() == "CALENDAR":

        start_time = event.get("start_time")
        end_time = event.get("end_time")

        normalized_start = None
        normalized_end = None

        try:
            if start_time:
                normalized_start = datetime.fromisoformat(
                    start_time.replace("Z", "+00:00")
                ).isoformat()

        except ValueError:
            warnings.append("Invalid calendar start timestamp")

        try:
            if end_time:
                normalized_end = datetime.fromisoformat(
                    end_time.replace("Z", "+00:00")
                ).isoformat()

        except ValueError:
            warnings.append("Invalid calendar end timestamp")

        attendees = [
            normalize_email(email)
            for email in event.get("attendees", [])
        ]

        normalized = {
            "source": "CALENDAR",
            "source_id": event.get("event_id"),
            "title": normalize_text(event.get("title")),
            "organizer": normalize_email(event.get("organizer")),
            "attendees": attendees,
            "meeting_date": (
                normalized_start[:10]
                if normalized_start else None
            ),
            "meeting_time": (
                normalized_start[11:16]
                if normalized_start else None
            ),
            "start_time": normalized_start,
            "end_time": normalized_end,
            "location": normalize_text(event.get("location")),
            "description": normalize_text(event.get("description")),
            "status": normalize_text(event.get("status")),
            "is_recurring": event.get("is_recurring", False),
            "original_data": event
        }

    else:
        raise ValueError(
            f"Unsupported source: {source}"
        )

    normalized["warnings"] = warnings

    return normalized