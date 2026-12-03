from fastapi import APIRouter, Depends, HTTPException
from pydantic import TypeAdapter
from sqlalchemy import Connection

from app.core.database import get_conn
from app.services import books
from app.services.books import BookDetail, BookSummary

router = APIRouter(prefix="/api/v1/books", tags=["books"])

# The static export writes the same JSON with these, so the site can read either.
SUMMARIES = TypeAdapter(list[BookSummary])
DETAIL = TypeAdapter(BookDetail)


@router.get("", response_model=list[BookSummary])
def list_books(conn: Connection = Depends(get_conn)):
    """The 73 books in Catholic order. The live site reads the same data from /data/books.json."""
    return books.list_books(conn)


@router.get("/{slug}", response_model=BookDetail)
def get_book(slug: str, conn: Connection = Depends(get_conn)):
    try:
        return books.get_book(conn, slug)
    except books.BookNotFound:
        raise HTTPException(404, "Book not found")
