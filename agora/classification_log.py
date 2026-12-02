"""Disposable, local diagnostics: no exam text, passages or answer explanations."""
import json
import sqlite3
from contextlib import closing


def write(storage,aid,signature,records):
    try:
        with closing(sqlite3.connect(storage.directory/'classification-v9-diagnostics.sqlite3')) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (attempt_id INTEGER PRIMARY KEY, signature TEXT NOT NULL, reasons TEXT NOT NULL)')
            db.execute('INSERT OR REPLACE INTO runs VALUES (?,?,?)',(aid,signature,json.dumps(records,ensure_ascii=False)))
    except (OSError,sqlite3.Error):
        pass  # Diagnostics must not prevent saving the actual topic links.


def read(storage,aid,signature):
    path=storage.directory/'classification-v9-diagnostics.sqlite3'
    if not path.is_file(): return {}
    try:
        with closing(sqlite3.connect(path)) as db:
            row=db.execute('SELECT reasons FROM runs WHERE attempt_id=? AND signature=?',(aid,signature)).fetchone()
        return json.loads(row[0]) if row else {}
    except (OSError,sqlite3.Error,ValueError): return {}
