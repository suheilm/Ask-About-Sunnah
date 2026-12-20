"""Parsers for the two specific English PDF editions in data/raw."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path
import pymupdf
from quality import needs_context

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data/processed'
RAW = ROOT / 'data/raw'
DB = DATA / 'sunnah.db'
SOURCES = [
    ('bukhari', 'Sahih-al-Bukhari-English.pdf', 'M. Muhsin Khan', 7, 1700),
    ('muslim', 'Sahih-Muslim-English.pdf', 'Abdul Hamid Siddiqui', 60, 1800),
]
REF = re.compile(r'(?:V ?olume (\d+), )?Book (\d+), Number (\d+[a-z]?):', re.I)
STOP = re.compile(r'^(?:Book \d+:|Chapter \d+:|Introduction$|SAHIH$)', re.I)


def parse(pages, name, filename, translator, first, total):
    records = []
    current = None
    for page, text in enumerate(pages, 1):
        if page < first:
            continue
        lines = [x.strip() for x in text.splitlines()]
        if not lines[0].startswith('SAHIH') or not lines[-1].endswith(f'{page} / {total}'):
            raise ValueError(f'Unexpected layout in {filename} page {page}')
        # Running titles occupy two lines, occasionally three.
        body = lines[2:-1]
        if body and body[0].isupper() and body[0] != 'SAHIH':
            body = body[1:]
        for line in body:
            match = REF.fullmatch(line)
            if match:
                volume, book, number = match.groups()
                current = dict(id=f'{name}-{volume or 0}-{book}-{number}',
                               collection=name, translator=translator, file=filename,
                               volume=volume, book=book, number=number, page_start=page,
                               page_end=page, reference=line[:-1].replace('V olume','Volume'),
                               lines=[])
                records.append(current)
            elif STOP.match(line):
                current = None
            elif current and line:
                current['lines'].append(line)
                current['page_end'] = page
    for r in records:
        raw = '\n'.join(r.pop('lines'))
        r['raw_text'] = raw
        r['text'] = ' '.join(re.sub(r'(?<=[a-z])-\n(?=[a-z])', '', raw).split())
    return records


def build():
    DATA.mkdir(parents=True, exist_ok=True)
    rows, report = [], {}
    for source in SOURCES:
        name, filename, _, _, total = source
        path = RAW / filename
        with pymupdf.open(path) as doc:
            if len(doc) != total:
                raise ValueError(f'Check edition of {filename}')
            records = parse((p.get_text() for p in doc), *source)
        for r in records:
            r["needs_review"] = needs_context(r["text"])
        report[name] = dict(pages=total, records=len(records),
                            withheld=sum(r["needs_review"] for r in records),
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            cross_page=sum(r['page_end'] > r['page_start'] for r in records),
                            empty=[r['id'] for r in records if not r['text']])
        rows.extend(records)
    print(json.dumps(report, indent=2))
    (DATA/'report.json').write_text(json.dumps(report, indent=2))
    if any(v['empty'] for v in report.values()) or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Empty or duplicate record. Check report before indexing.')
    if [int(r['number']) for r in rows if r['collection']=='muslim'] != list(range(1,7191)):
        raise ValueError('Unexpected Muslim numbering')
    tmp = DATA/'build.db'
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    with db:
        db.execute('CREATE TABLE records(id TEXT PRIMARY KEY, doc TEXT)')
        db.execute("CREATE VIRTUAL TABLE search USING fts5(body, tokenize='porter unicode61')")
        for r in rows:
            if r["needs_review"]:
                continue
            rid = db.execute('INSERT INTO records VALUES (?,?)', (r['id'], json.dumps(r))).lastrowid
            db.execute('INSERT INTO search(rowid,body) VALUES (?,?)', (rid,r['text']))
    db.close()
    tmp.replace(DB)
    (DATA/'hadith.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))


if __name__ == '__main__':
    build()
