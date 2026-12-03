from fastapi import APIRouter, Depends, HTTPException
from pydantic import TypeAdapter
from sqlalchemy import Connection

from app.core.database import get_conn
from app.services import events
from app.services.events import EventDetail, EventSummary

router = APIRouter(prefix="/api/v1/events", tags=["events"])

# The static export writes the same JSON with these, so the site can read either.
SUMMARIES = TypeAdapter(list[EventSummary])
DETAIL = TypeAdapter(EventDetail)


@router.get("", response_model=list[EventSummary])
def list_events(conn: Connection = Depends(get_conn)):
    """Every published event, in Bible order. The live site reads /data/events.json instead."""
    return events.list_events(conn)


@router.get("/{slug}", response_model=EventDetail)
def get_event(slug: str, conn: Connection = Depends(get_conn)):
    try:
        return events.get_event(conn, slug)
    except events.EventNotFound:
        raise HTTPException(404, "Event not found")
