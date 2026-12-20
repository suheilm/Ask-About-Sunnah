import json
import re
import sqlite3
from contextlib import closing
from ingest import DB

STOP = set("""a an the it this that allowed permissible which about what how who why where when does do did should could would can
is in was to at my me for and or of on have has there are be that i you us we our
say says said tell show teach teaches teachings taught prophet muhammad hadith hadiths
sunnah islam islamic according explain regarding please with from role play""".split())


def local(question, collection='', limit=10):
    words = list(dict.fromkeys(w for w in re.findall(r"[a-z0-9]+",question.lower()) if w not in STOP))
    if not words or len(words)>24:
        return []
    query = ' AND '.join(f'"{word}"' for word in words)
    with closing(sqlite3.connect(DB)) as db:
        return [json.loads(row[0]) for row in db.execute(
            """SELECT doc FROM search JOIN records ON records.rowid=search.rowid
            WHERE search MATCH ? AND id LIKE ? ORDER BY rank LIMIT ?""",
            (query,collection+'%',limit))]


def lookup(ids):
    with closing(sqlite3.connect(DB)) as db:
        return [json.loads(row[0]) for key in dict.fromkeys(ids)
                if (row:=db.execute('SELECT doc FROM records WHERE id=?',(key,)).fetchone())]
