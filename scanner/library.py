"""Local, single-user document storage. Originals and final scans are kept separately."""
import os, sqlite3, json, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from scanner.session import current, signature

def database_path():
    return Path(os.environ.get("SMARTSCAN_DATA_DIR", Path.home()/".smartscan"))/"documents.sqlite3"

@contextmanager
def connection():
    path=database_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path, timeout=30)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS documents(
          id TEXT PRIMARY KEY, name TEXT NOT NULL, created TEXT NOT NULL,
          updated TEXT NOT NULL, thumbnail TEXT NOT NULL, page_count INTEGER NOT NULL,
          size INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS pages(
          doc_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
          position INTEGER NOT NULL, meta TEXT NOT NULL, raw BLOB NOT NULL,
          output BLOB NOT NULL, PRIMARY KEY(doc_id,position));
        CREATE TABLE IF NOT EXISTS preferences(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def list_documents():
    with connection() as db:
        return [dict(r) for r in db.execute("SELECT * FROM documents ORDER BY updated DESC")]

def save_document(name,pages,doc_id=None):
    name=name.strip()
    if not name or len(name)>120: raise ValueError("Enter a name of 1–120 characters.")
    if not pages or not all(current(p) for p in pages): raise ValueError("All pages must be ready.")
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc_id=doc_id or uuid.uuid4().hex
    with connection() as db:
        old=db.execute("SELECT created FROM documents WHERE id=?",(doc_id,)).fetchone()
        created=old["created"] if old else now
        size=sum(len(p["raw"])+len(p["output"]) for p in pages)
        db.execute("""INSERT INTO documents VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET name=excluded.name, updated=excluded.updated,
            thumbnail=excluded.thumbnail,page_count=excluded.page_count,size=excluded.size""",
            (doc_id,name,created,now,pages[0]["output_preview"],len(pages),size))
        db.execute("DELETE FROM pages WHERE doc_id=?",(doc_id,))
        for i,p in enumerate(pages):
            meta={k:v for k,v in p.items() if k not in ("raw","output","signature")}
            db.execute("INSERT INTO pages VALUES(?,?,?,?,?)",
                (doc_id,i,json.dumps(meta),p["raw"],p["output"]))
    return doc_id

def load_document(doc_id):
    with connection() as db:
        doc=db.execute("SELECT * FROM documents WHERE id=?",(doc_id,)).fetchone()
        if doc is None: raise KeyError("Document not found.")
        pages=[]
        for row in db.execute("SELECT * FROM pages WHERE doc_id=? ORDER BY position",(doc_id,)):
            p=json.loads(row["meta"])
            p.update(raw=row["raw"],output=row["output"])
            p["signature"]=signature(p)
            pages.append(p)
        return dict(doc),pages

def rename_document(doc_id,name):
    name=name.strip()
    if not name or len(name)>120: raise ValueError("Enter a name of 1–120 characters.")
    with connection() as db:
        db.execute("UPDATE documents SET name=?,updated=? WHERE id=?",
                   (name,datetime.now(timezone.utc).isoformat(timespec="seconds"),doc_id))

def delete_document(doc_id):
    with connection() as db: db.execute("DELETE FROM documents WHERE id=?",(doc_id,))

def load_preferences():
    with connection() as db: return {r["key"]:json.loads(r["value"]) for r in db.execute("SELECT * FROM preferences")}

def save_preferences(values):
    with connection() as db:
        db.executemany("INSERT OR REPLACE INTO preferences VALUES (?,?)",[(k,json.dumps(v)) for k,v in values.items()])
