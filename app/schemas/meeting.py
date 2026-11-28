from typing import Optional
from pydantic import BaseModel, ConfigDict


class CRMEventSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    crm_id: str
    subject: str
    client_name: Optional[str] = None
    client_company: Optional[str] = None
    relationship_owner: Optional[str] = None
    meeting_date: str
    meeting_time: Optional[str] = None
    meeting_type: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[str] = None


class CalendarEventSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    event_id: str
    title: str
    organizer: Optional[str] = None
    attendees: list[str] = []
    start_time: str
    end_time: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    is_recurring: bool = False
    status: Optional[str] = None
    created_at: Optional[str] = None