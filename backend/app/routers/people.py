from fastapi import APIRouter, Depends, HTTPException
from pydantic import TypeAdapter
from sqlalchemy import Connection

from app.core.database import get_conn
from app.services import people
from app.services.people import PersonDetail, PersonSummary

router = APIRouter(prefix="/api/v1/people", tags=["people"])

# The static export writes the same JSON with these, so the site can read either.
SUMMARIES = TypeAdapter(list[PersonSummary])
DETAIL = TypeAdapter(PersonDetail)


@router.get("", response_model=list[PersonSummary])
def list_people(conn: Connection = Depends(get_conn)):
    """Everyone named in the Bible. The live site reads the same data from /data/people.json."""
    return people.list_people(conn)


@router.get("/{slug}", response_model=PersonDetail)
def get_person(slug: str, conn: Connection = Depends(get_conn)):
    try:
        return people.get_person(conn, slug)
    except people.PersonNotFound:
        raise HTTPException(404, "Person not found")
