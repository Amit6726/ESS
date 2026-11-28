
import json
from pathlib import Path
from typing import Type

from pydantic import BaseModel, ValidationError

from app.schemas.meeting import (
    CRMEventSchema,
    CalendarEventSchema,
)


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"


def load_json_file(file_path: Path):
    """
    Load JSON data and validate that the root element is a list.
    """

    if not file_path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    try:
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON file: {file_path}"
        ) from exc

    if not isinstance(data, list):
        raise ValueError(
            f"Expected a JSON array in file: {file_path}"
        )

    return data


def validate_records(
    records: list,
    schema: Type[BaseModel]
):
    """
    Validate records using the provided Pydantic schema.
    Invalid records are returned separately.
    """

    valid_records = []
    invalid_records = []

    for index, record in enumerate(records):
        try:
            validated_record = schema.model_validate(record)
            valid_records.append(validated_record)

        except ValidationError as exc:
            invalid_records.append({
                "index": index,
                "record": record,
                "errors": exc.errors(),
            })

    return {
        "total": len(records),
        "valid": len(valid_records),
        "invalid": len(invalid_records),
        "valid_records": valid_records,
        "invalid_records": invalid_records,
    }


def ingest_events():
    """
    Ingest CRM and Calendar records.
    """

    crm_file = DATA_DIR / "crm_events.json"
    calendar_file = DATA_DIR / "calendar_events.json"

    crm_data = load_json_file(crm_file)
    calendar_data = load_json_file(calendar_file)

    crm_result = validate_records(
        crm_data,
        CRMEventSchema,
    )

    calendar_result = validate_records(
        calendar_data,
        CalendarEventSchema,
    )

    return {
        "crm": crm_result,
        "calendar": calendar_result,
    }
