"""List the English Bibles your API.Bible key can use, Catholic editions first.

    python -m scripts.list_api_bible_translations

Needs API_BIBLE_KEY in backend/.env (the key isn't printed). Use it to see whether API.Bible offers
a Catholic edition of a translation (with the deuterocanonical books) before adding one, and to
read each Bible's copyright line, which its citation must follow. The site uses the NLT Catholic
Edition (b907c8622b59a1f7-01); the GNT is off; its Catholic edition is 61fd76eafa1577c2-01 (migration
catholic_sources). To add a translation, follow docs/api-bible-rules.md.
"""

import re

import httpx

from app.core.config import get_settings

CATHOLIC = re.compile(r"catholic|deutero|apocrypha|douay|jerusalem|new american|NABRE|RSV-?CE|confraternity", re.I)


def main() -> None:
    settings = get_settings()
    if not settings.api_bible_key:
        raise SystemExit("API_BIBLE_KEY isn't set in backend/.env")
    with httpx.Client(base_url=settings.api_bible_base_url, headers={"api-key": settings.api_bible_key}, timeout=30) as c:
        r = c.get("/bibles", params={"language": "eng"})
        if r.status_code != 200:
            raise SystemExit(f"API.Bible answered {r.status_code}; check the key")
        bibles = r.json()["data"]
    rows = []
    for b in bibles:
        about = " ".join(filter(None, [b.get("name"), b.get("nameLocal"), b.get("description"), b.get("abbreviation")]))
        rows.append((not CATHOLIC.search(about), b["name"], b["abbreviation"], b["id"], b.get("description") or "",
                     re.sub(r"\s+", " ", b.get("copyright") or "").strip()))
    for other, name, abbreviation, bible_id, description, copyright_line in sorted(rows):
        print(f"{'' if other else 'CATHOLIC? '}{name} ({abbreviation}) id={bible_id} {description}")
        if copyright_line:
            print(f"    copyright: {copyright_line}")
    print(f"\n{len(rows)} English Bibles. Lines marked CATHOLIC? mention a Catholic edition or the deuterocanon; "
          "check each one's books before using it.")


if __name__ == "__main__":
    main()
