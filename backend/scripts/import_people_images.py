"""Fill in an artwork for each person who has a Wikidata id, from Wikimedia Commons.

    python -m scripts.import_people_images

Run by the weekly "Weekly data" workflow, after scripts.seed_evidence has set the Wikidata ids.

The picture is whatever Wikidata gives as the person's image (P18): usually a painting, icon, or
statue made centuries later. The site always labels it as an artwork, never as evidence or a true
likeness, and shows it only with its license, credit, and a link to its Commons page, like the
artifact photos. A person whose Wikidata item has no image, or whose image has no license on
Commons, shows text only.
"""

import time

import httpx
from sqlalchemy import Connection, text

from scripts.import_wikidata_artifacts import PAUSE, USER_AGENT, Photo, _get, fetch_photos

WIKIDATA_API = "https://www.wikidata.org/w/api.php"


def image_files(entities: dict) -> dict[str, str]:
    """Wikidata id -> the Commons file name of its first image (P18)."""
    out = {}
    for qid, e in (entities or {}).items():
        for claim in ((e.get("claims") or {}).get("P18") or []):
            name = ((claim.get("mainsnak") or {}).get("datavalue") or {}).get("value")
            if isinstance(name, str) and name:
                out[qid] = name.replace("_", " ")
                break
    return out


def fetch(client: httpx.Client, qids: list[str]) -> dict[str, Photo]:
    files: dict[str, str] = {}
    for i in range(0, len(qids), 50):  # the API allows 50 ids per request
        data = _get(client, WIKIDATA_API, {"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]),
                                           "props": "claims", "format": "json"})
        files.update(image_files(data.get("entities")))
        time.sleep(PAUSE)
    photos = fetch_photos(client, sorted(set(files.values()))) if files else {}
    return {qid: photos[f] for qid, f in files.items() if f in photos}


def save(conn: Connection, photos: dict[str, Photo], qids: list[str]) -> int:
    rows = [{"q": q, "url": p.url if (p := photos.get(q)) else None, "license": p.license if p else None,
             "credit": p.credit if p else None, "source": p.source_url if p else None} for q in qids]
    for r in rows:
        conn.execute(text("""UPDATE people SET image_url = :url, image_license = :license,
                                 image_credit = :credit, image_source_url = :source
                             WHERE wikidata_id = :q"""), r)
    return sum(1 for r in rows if r["url"])


def main() -> None:
    from app.core.database import engine

    with engine.connect() as conn:
        qids = sorted(conn.execute(text("SELECT wikidata_id FROM people WHERE wikidata_id IS NOT NULL")).scalars())
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=90) as client:
        photos = fetch(client, qids)
    with engine.begin() as conn:
        print({"people_with_wikidata": len(qids), "with_artwork": save(conn, photos, qids)})


if __name__ == "__main__":
    main()

