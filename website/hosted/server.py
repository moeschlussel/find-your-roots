"""Private family archive. Start with the setup guide in this directory."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import wraps
import getpass
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import sys
import time
from urllib.parse import urlsplit

from flask import Flask, abort, g, jsonify, make_response, request, send_file
from PIL import Image
from werkzeug.security import check_password_hash, generate_password_hash

SITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SITE))
from build import render, validate

ROLES = ("reader", "contributor", "owner")
NOTE_KINDS = ("confirm", "correct", "add", "answer", "photo")
SESSION = 8 * 60 * 60
UPLOAD_LIMIT = 5 * 1024 * 1024
TOUR_LIMIT = 64 * 1024 * 1024
DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY, password TEXT NOT NULL, role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
    expires INTEGER NOT NULL, csrf TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (username TEXT, created INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS attempt_time ON attempts(created);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY, author TEXT NOT NULL, kind TEXT NOT NULL, context TEXT NOT NULL,
    message TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new',
    created TEXT NOT NULL, reviewed_by TEXT, reviewed_at TEXT
);
CREATE TABLE IF NOT EXISTS files (
    note INTEGER NOT NULL REFERENCES notes(id), position INTEGER NOT NULL,
    mime TEXT NOT NULL, body BLOB NOT NULL, PRIMARY KEY(note, position)
);
CREATE TABLE IF NOT EXISTS media (
    id TEXT PRIMARY KEY, mime TEXT NOT NULL, body BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS saved (
    username TEXT REFERENCES users(username) ON DELETE CASCADE, kind TEXT NOT NULL,
    item TEXT NOT NULL, PRIMARY KEY(username, kind, item)
);
CREATE TABLE IF NOT EXISTS preferences (
    username TEXT PRIMARY KEY REFERENCES users(username) ON DELETE CASCADE, person TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, note INTEGER,
    occurred TEXT NOT NULL
);
"""
LOGIN = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Private family archive</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;
background:#0c1933;color:#1a2943;font:16px/1.5 system-ui}main{width:min(440px,calc(100% - 28px));
background:#f8f2e5;border-radius:16px;padding:28px}h1{font:2.2rem Georgia,serif;margin:.4rem 0}
form,label{display:grid;gap:.45rem}form{gap:.85rem}input,button{font:inherit;border-radius:7px;
border:1px solid #8a8e95;padding:.6rem .8rem}button{background:#192c50;color:white;cursor:pointer}
</style><main><p>Family archive</p><h1>Sign in</h1><p>Use the account created by your archive owner.</p>
<form><label>Username<input name="username" autocomplete="username" required maxlength="40"></label>
<label>Password<input name="password" type="password" autocomplete="current-password" required maxlength="160"></label>
<button>Enter archive</button><p role="status"></p></form></main>
<script nonce="NONCE">
const form=document.querySelector('form');
form.addEventListener('submit',async event=>{
 event.preventDefault();
 const status=form.querySelector('[role=status]');
 const fields=Object.fromEntries(new FormData(form));
 status.textContent='Signing in…';
 try{
  const reply=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(fields)});
  if(reply.ok){location.replace('/'+location.hash);return}
  status.textContent=reply.status===429?'Too many attempts. Try again in a few minutes.':'Sign-in failed. Check your username and password.';
 }catch{status.textContent='The archive is unavailable. Try again.'}
});
</script></html>"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


@contextmanager
def database(folder):
    connection = sqlite3.connect(folder / "archive.sqlite", timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(folder):
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    with database(folder) as conn:
        conn.executescript(DB_SCHEMA)


def load_case(folder):
    case = json.loads((folder / "case.json").read_text(encoding="utf-8"))
    validate(case)
    return case


def update_case(folder, source):
    case = json.loads(source.read_text(encoding="utf-8"))
    validate(case)
    target = folder / "case.json"
    scratch = folder / (".case-" + secrets.token_hex(8))
    try:
        with os.fdopen(os.open(scratch, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8") as output:
            json.dump(case, output, ensure_ascii=False, allow_nan=False, indent=2)
        scratch.replace(target)
    finally:
        scratch.unlink(missing_ok=True)


def safe_attachment(raw, filename):
    if not raw or len(raw) > UPLOAD_LIMIT:
        raise ValueError("Each attachment must be between 1 byte and 5 MB.")
    extension = Path(filename).suffix.lower()
    if extension == ".pdf" and raw.startswith(b"%PDF-"):
        return "application/pdf", raw
    if extension not in (".jpg", ".jpeg", ".png", ".webp"):
        raise ValueError("Choose a JPEG, PNG, WebP, or PDF.")
    try:
        with Image.open(io.BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as img:
            if img.width * img.height > 16_000_000:
                raise ValueError("Images must be at most 16 megapixels.")
            img.load()
            converted = img.convert("RGB")
            clean = io.BytesIO()
            converted.save(clean, format="JPEG", quality=90)
    except (OSError, Image.DecompressionBombError):
        raise ValueError("The attachment could not be read as an image.") from None
    if clean.tell() > UPLOAD_LIMIT:
        raise ValueError("The processed image exceeds 5 MB.")
    return "image/jpeg", clean.getvalue()


def file_response(mime, raw, name, download):
    extension = {"application/pdf":".pdf","image/jpeg":".jpg","video/mp4":".mp4"}[mime]
    return send_file(io.BytesIO(raw), mimetype=mime, as_attachment=download or mime == "application/pdf",
                     download_name=name + extension, max_age=0)


def app_for(folder, origin):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 2 * UPLOAD_LIMIT + 128 * 1024
    app.config["MAX_FORM_MEMORY_SIZE"] = 256 * 1024
    app.config["MAX_FORM_PARTS"] = 12
    parsed = urlsplit(origin)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username
            or parsed.password or parsed.query or parsed.fragment or parsed.path):
        raise ValueError("Origin must be an exact URL such as https://archive.example.org")
    secure = parsed.scheme == "https"
    if not secure and parsed.hostname != "127.0.0.1":
        raise ValueError("Plain HTTP is available only at 127.0.0.1")
    cookie = "__Host-family-archive" if secure else "family-archive-local"
    dummy_password = generate_password_hash(secrets.token_urlsafe(36))

    @app.before_request
    def gate_origin():
        if request.host.lower() != parsed.netloc.lower():
            abort(400)
        if request.method == "POST" and request.headers.get("Origin") != origin:
            abort(403)
        g.nonce = secrets.token_urlsafe(18)

    @app.after_request
    def headers(result):
        result.headers["Cache-Control"] = "no-store, private"
        result.headers["X-Content-Type-Options"] = "nosniff"
        result.headers["X-Frame-Options"] = "DENY"
        result.headers["Referrer-Policy"] = "no-referrer"
        if hasattr(g, "nonce"):
            result.headers["Content-Security-Policy"] = (
                f"default-src 'none'; script-src 'nonce-{g.nonce}'; style-src 'unsafe-inline'; "
                "img-src 'self' data:; media-src 'self'; connect-src 'self'; form-action 'none'; "
                "base-uri 'none'; frame-ancestors 'none'"
            )
        return result

    def identity():
        token = request.cookies.get(cookie, "")
        if not token or len(token) > 100:
            return None
        with database(folder) as conn:
            return conn.execute(
                "SELECT users.username, role, csrf FROM users JOIN sessions USING(username) "
                "WHERE token=? AND expires>?",
                (digest(token), int(time.time())),
            ).fetchone()

    def permitted(*roles):
        def decorate(route):
            @wraps(route)
            def wrapped(*args, **kwargs):
                g.user = identity()
                if g.user is None:
                    abort(401)
                if g.user["role"] not in roles:
                    abort(403)
                if request.method == "POST" and not hmac.compare_digest(
                        request.headers.get("X-Archive-CSRF", ""), g.user["csrf"]):
                    abort(403)
                return route(*args, **kwargs)
            return wrapped
        return decorate

    def item_exists(kind, item):
        case = load_case(folder)
        field = {"person":"people", "source":"sources", "question":"questions", "story":"stories"}.get(kind)
        return field is not None and any(row["id"] == item for row in case[field])

    @app.get("/")
    def archive():
        who = identity()
        if who is None:
            return LOGIN.replace("NONCE", g.nonce)
        case = load_case(folder)
        with database(folder) as conn:
            preference=conn.execute("SELECT person FROM preferences WHERE username=?", (who["username"],)).fetchone()
        start = json.dumps(dict(who,preferred=preference["person"] if preference else None), ensure_ascii=True).replace("<", "\\u003c")
        client = (Path(__file__).with_name("client.js")).read_text(encoding="utf-8")
        page = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n', "", render(case), count=1)
        page = page.replace("<script>", f'<script nonce="{g.nonce}">', 1)
        insert = f'<script nonce="{g.nonce}">window.archiveAccount={start};\n{client}</script>\n'
        return page.replace('<script type="application/json"', insert+'<script type="application/json"', 1)

    @app.post("/api/login")
    def login():
        fields = request.get_json(silent=True)
        if not isinstance(fields, dict):
            abort(400)
        username, password = fields.get("username"), fields.get("password")
        if (not isinstance(username, str) or not isinstance(password, str)
                or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,39}", username) or len(password) > 160):
            abort(400)
        instant = int(time.time())
        with database(folder) as conn:
            conn.execute("DELETE FROM attempts WHERE created<?", (instant-600,))
            global_count, user_count = conn.execute(
                "SELECT count(*), count(CASE WHEN username=? THEN 1 END) FROM attempts", (username,)
            ).fetchone()
            if global_count >= 50 or user_count >= 8:
                abort(429)
            conn.execute("INSERT INTO attempts VALUES (?,?)", (username, instant))
            user = conn.execute("SELECT password FROM users WHERE username=?", (username,)).fetchone()
        if not check_password_hash(user["password"] if user else dummy_password, password) or not user:
            return jsonify(error="Sign-in failed."), 401
        token = secrets.token_urlsafe(32)
        with database(folder) as conn:
            conn.execute("DELETE FROM sessions WHERE expires<=? OR token=?", (instant, digest(request.cookies.get(cookie,""))))
            conn.execute("DELETE FROM attempts WHERE username=?", (username,))
            conn.execute("INSERT INTO sessions VALUES (?,?,?,?)", (digest(token),username,instant+SESSION,secrets.token_urlsafe(24)))
        response = make_response(jsonify(ok=True))
        response.set_cookie(cookie, token, max_age=SESSION, httponly=True, secure=secure, samesite="Strict", path="/")
        return response

    @app.post("/api/logout")
    @permitted(*ROLES)
    def logout():
        with database(folder) as conn:
            conn.execute("DELETE FROM sessions WHERE token=?", (digest(request.cookies[cookie]),))
        response = make_response(jsonify(ok=True))
        response.delete_cookie(cookie, path="/", secure=secure, samesite="Strict", httponly=True)
        return response

    @app.get("/api/edition")
    @permitted(*ROLES)
    def edition():
        return jsonify(load_case(folder))

    @app.get("/api/media/<item>")
    @permitted(*ROLES)
    def media(item):
        case = load_case(folder)
        source_references = {row.get("asset"):row.get("assetType") for row in case["sources"]}
        tour_references = {row.get("media") for row in case.get("tour",[])}
        if item not in source_references and item not in tour_references:
            abort(404)
        with database(folder) as conn:
            file = conn.execute("SELECT mime,body FROM media WHERE id=?", (item,)).fetchone()
        if file is None:
            abort(404)
        mime=file["mime"]
        is_source=(source_references.get(item)=="image" and mime=="image/jpeg") or (
            source_references.get(item)=="document" and mime=="application/pdf")
        if not is_source and not (item in tour_references and mime=="video/mp4"):
            abort(404)
        return file_response(mime,file["body"],"archive-item",False)

    @app.post("/api/notes")
    @permitted("owner", "contributor")
    def submit():
        category = request.form.get("kind", "")
        context = request.form.get("context", "")
        kind, _, item = context.partition(":")
        message = request.form.get("message", "").strip()
        reason = request.form.get("reason", "").strip()
        uploads = [file for file in request.files.getlist("attachment") if file.filename]
        if (category not in NOTE_KINDS or not item_exists(kind,item)
                or not 1 <= len(message) <= 4000 or len(reason) > 4000
                or len(uploads) > 2 or (category=="correct" and not reason)):
            return jsonify(error="Check the context, note, reason and attachment limits."), 400
        try:
            safe = [safe_attachment(file.stream.read(UPLOAD_LIMIT+1), file.filename) for file in uploads]
        except ValueError as error:
            return jsonify(error=str(error)), 400
        with database(folder) as conn:
            note = conn.execute(
                "INSERT INTO notes(author,kind,context,message,reason,created) VALUES (?,?,?,?,?,?)",
                (g.user["username"],category,context,message,reason,now())
            ).lastrowid
            conn.executemany("INSERT INTO files VALUES (?,?,?,?)",
                             [(note,index,mime,body) for index,(mime,body) in enumerate(safe)])
        return jsonify(id=note), 201

    @app.get("/api/inbox")
    @permitted("owner")
    def inbox():
        with database(folder) as conn:
            notes = conn.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
            items = {row["id"]:dict(row,attachments=[]) for row in notes}
            for row in conn.execute("SELECT note,position,mime FROM files ORDER BY note,position"):
                items[row["note"]]["attachments"].append({"position":row["position"],"mime":row["mime"]})
        return jsonify(list(items.values()))

    @app.post("/api/inbox/<int:note>/status")
    @permitted("owner")
    def review(note):
        payload = request.get_json(silent=True)
        status = payload.get("status") if isinstance(payload,dict) else None
        if status not in ("new","reviewed","resolved"):
            abort(400)
        with database(folder) as conn:
            changed = conn.execute(
                "UPDATE notes SET status=?,reviewed_by=?,reviewed_at=? WHERE id=?",
                (status,g.user["username"],now(),note),
            ).rowcount
            if not changed:
                abort(404)
            conn.execute("INSERT INTO audit(actor,action,note,occurred) VALUES (?,?,?,?)",
                         (g.user["username"],status,note,now()))
        return jsonify(ok=True)

    @app.get("/api/inbox/<int:note>/attachment/<int:position>")
    @permitted("owner")
    def attachment(note,position):
        with database(folder) as conn:
            file = conn.execute("SELECT mime,body FROM files WHERE note=? AND position=?", (note,position)).fetchone()
        if not file:
            abort(404)
        return file_response(file["mime"],file["body"],"submitted-attachment",True)

    @app.post("/api/preference")
    @permitted(*ROLES)
    def preference():
        payload=request.get_json(silent=True)
        item=payload.get("person") if isinstance(payload,dict) else None
        if not isinstance(item,str) or not item_exists("person",item):
            abort(400)
        with database(folder) as conn:
            conn.execute("INSERT INTO preferences VALUES (?,?) ON CONFLICT(username) "
                         "DO UPDATE SET person=excluded.person",(g.user["username"],item))
        return jsonify(ok=True)

    @app.get("/api/saved")
    @permitted(*ROLES)
    def saved():
        with database(folder) as conn:
            rows = conn.execute("SELECT kind,item FROM saved WHERE username=? ORDER BY kind,item", (g.user["username"],))
            return jsonify([dict(row) for row in rows])

    @app.post("/api/saved")
    @permitted(*ROLES)
    def save():
        payload = request.get_json(silent=True)
        if not isinstance(payload,dict):
            abort(400)
        kind,item,keep = (payload.get(k) for k in ("kind","item","keep"))
        if not isinstance(kind,str) or not isinstance(item,str) or type(keep) is not bool or (keep and not item_exists(kind,item)):
            abort(400)
        with database(folder) as conn:
            key = (g.user["username"],kind,item)
            if keep:
                conn.execute("INSERT OR IGNORE INTO saved VALUES (?,?,?)",key)
            else:
                conn.execute("DELETE FROM saved WHERE username=? AND kind=? AND item=?",key)
        return jsonify(ok=True)

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    publish = commands.add_parser("install-case")
    publish.add_argument("case", type=Path)
    user = commands.add_parser("user")
    user.add_argument("name")
    user.add_argument("role", choices=ROLES)
    revoke = commands.add_parser("revoke")
    revoke.add_argument("name")
    asset = commands.add_parser("media")
    asset.add_argument("id")
    asset.add_argument("file",type=Path)
    backup = commands.add_parser("backup")
    backup.add_argument("destination", type=Path)
    notes = commands.add_parser("notes")
    notes.add_argument("--status", choices=("new","reviewed","resolved","all"), default="new")
    notes.add_argument("--id", type=int)
    running = commands.add_parser("serve")
    running.add_argument("--port", type=int, default=8080)
    running.add_argument("--origin")
    args = parser.parse_args()
    folder = args.private_dir.resolve()
    if any((parent / ".git").exists() for parent in (folder,*folder.parents)):
        parser.error("Use a private data folder outside all repositories")
    if os.name == "posix":
        os.umask(0o077)
    initialize(folder)
    match args.command:
        case "install-case":
            update_case(folder,args.case)
            print("Installed reviewed case.")
        case "user":
            if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,39}", args.name):
                parser.error("Use lowercase letters, digits, periods, hyphens or underscores")
            password = getpass.getpass("New password: ")
            if not 14 <= len(password) <= 160 or password != getpass.getpass("Repeat password: "):
                parser.error("Passwords must match and be 14–160 characters")
            with database(folder) as conn:
                conn.execute("INSERT INTO users VALUES (?,?,?) ON CONFLICT(username) "
                             "DO UPDATE SET password=excluded.password,role=excluded.role",
                             (args.name,generate_password_hash(password),args.role))
                conn.execute("DELETE FROM sessions WHERE username=?", (args.name,))
            print("Account saved. Previous sessions revoked.")
        case "revoke":
            with database(folder) as conn:
                conn.execute("DELETE FROM users WHERE username=?", (args.name,))
            print("Account and sessions revoked. Evidence notes remain.")
        case "media":
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}",args.id):
                parser.error("Invalid media ID")
            with args.file.open("rb") as file:
                if args.file.suffix.lower()==".mp4":
                    raw=file.read(TOUR_LIMIT+1)
                    if not 12 <= len(raw) <= TOUR_LIMIT or raw[4:8]!=b"ftyp":
                        parser.error("Only MP4 tour videos up to 64 MB are supported")
                    mime="video/mp4"
                else:
                    mime,raw = safe_attachment(file.read(UPLOAD_LIMIT+1),args.file.name)
            with database(folder) as conn:
                conn.execute("INSERT INTO media VALUES (?,?,?) ON CONFLICT(id) "
                             "DO UPDATE SET mime=excluded.mime,body=excluded.body",(args.id,mime,raw))
            print("Private media stored. Reference it from an approved source to serve it.")
        case "notes":
            with database(folder) as conn:
                if args.id is not None:
                    rows = conn.execute("SELECT * FROM notes WHERE id=?", (args.id,)).fetchall()
                elif args.status == "all":
                    rows = conn.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
                else:
                    rows = conn.execute("SELECT * FROM notes WHERE status=? ORDER BY id DESC", (args.status,)).fetchall()
            print(json.dumps([dict(row) for row in rows],ensure_ascii=False,indent=2))
        case "backup":
            destination = args.destination.resolve()
            if any((parent / ".git").exists() for parent in (destination,*destination.parents)):
                parser.error("Use a private backup folder outside all repositories")
            if folder == destination or folder in destination.parents:
                parser.error("The backup must be outside the archive data folder")
            destination.mkdir(mode=0o700)
            with database(folder) as source, database(destination) as target:
                source.backup(target)
                target.execute("DELETE FROM sessions")
            shutil.copyfile(folder / "case.json", destination / "case.json")
            print("Saved the case and a consistent database copy. Sessions were omitted.")
        case "serve":
            from waitress import serve
            load_case(folder)
            origin = args.origin or f"http://127.0.0.1:{args.port}"
            serve(app_for(folder,origin),host="127.0.0.1",port=args.port,
                  max_request_body_size=2*UPLOAD_LIMIT+128*1024,clear_untrusted_proxy_headers=True)


if __name__ == "__main__":
    main()
