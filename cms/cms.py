#!/usr/bin/env python3
"""CMS Python staging untuk ERS Subaru Jakarta.

Stdlib-only admin service: login single-owner, SQLite, upload media aman,
validasi konten, publish statis atomik dengan rollback dan backup.
Pengunjung publik tetap menerima HTML statis dari nginx.
"""
import base64
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

ROOT_DEFAULT = Path(__file__).resolve().parent.parent
PBKDF2_ITERATIONS = 600_000
SESSION_HOURS = 12
MAX_FORM_BYTES = 1_000_000


def esc(value):
    return html.escape(str(value or ""), quote=True)


def utcnow():
    return datetime.now(timezone.utc)


def iso_now():
    return utcnow().isoformat(timespec="seconds")


def sha256_hex(text):
    return hashlib.sha256(str(text).encode()).hexdigest()


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        base64.b64encode(salt).decode(),
        base64.b64encode(digest).decode(),
    )


def verify_password(password, stored):
    try:
        scheme, iterations, salt_b64, digest_b64 = stored.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, int(iterations))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


@dataclass
class Config:
    root: Path
    data_dir: Path
    public_link: Path
    base: str = "/subaru-staging"
    host: str = "127.0.0.1"
    port: int = 3210
    cookie_path: str = "/subaru-staging-admin/"
    secure_cookie: bool = True
    setup_token_hash: str = ""
    max_upload_bytes: int = 5_000_000

    @property
    def db_path(self):
        return self.data_dir / "cms.db"

    @property
    def uploads_dir(self):
        return self.data_dir / "uploads"

    @property
    def releases_dir(self):
        return self.data_dir / "releases"

    @property
    def backups_dir(self):
        return self.data_dir / "backups"

    @classmethod
    def from_env(cls):
        root = Path(os.environ.get("CMS_ROOT", ROOT_DEFAULT)).resolve()
        data_dir = Path(os.environ.get("CMS_DATA_DIR", root / ".cms-data")).resolve()
        public_link = Path(os.environ.get("CMS_PUBLIC_LINK", root / "dist-staging")).resolve()
        return cls(
            root=root,
            data_dir=data_dir,
            public_link=public_link,
            base=os.environ.get("CMS_BASE", "/subaru-staging"),
            host=os.environ.get("CMS_HOST", "127.0.0.1"),
            port=int(os.environ.get("CMS_PORT", "3210")),
            cookie_path=os.environ.get("CMS_COOKIE_PATH", "/subaru-staging-admin/"),
            secure_cookie=os.environ.get("CMS_SECURE_COOKIE", "1") == "1",
            setup_token_hash=os.environ.get("CMS_SETUP_TOKEN_HASH", ""),
            max_upload_bytes=int(os.environ.get("CMS_MAX_UPLOAD_BYTES", "5000000")),
        )


class CMS:
    def __init__(self, config):
        self.config = config
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        self.config.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.config.releases_dir.mkdir(parents=True, exist_ok=True)
        self.config.backups_dir.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self):
        conn = sqlite3.connect(self.config.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        schema = self.config.root / "schema.sql"
        with self.connect() as conn:
            if schema.exists():
                conn.executescript(schema.read_text(encoding="utf-8"))
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS admin_users (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT NOT NULL UNIQUE,
                  password_hash TEXT NOT NULL,
                  created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );
                CREATE TABLE IF NOT EXISTS sessions (
                  token_hash TEXT PRIMARY KEY,
                  user_id INTEGER NOT NULL REFERENCES admin_users(id) ON DELETE CASCADE,
                  csrf_token TEXT NOT NULL,
                  expires_at TEXT NOT NULL,
                  created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );
                CREATE TABLE IF NOT EXISTS login_attempts (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT NOT NULL,
                  ip TEXT NOT NULL,
                  success INTEGER NOT NULL DEFAULT 0,
                  attempted_at TEXT NOT NULL DEFAULT (datetime('now'))
                );
                CREATE TABLE IF NOT EXISTS content_drafts (
                  id INTEGER PRIMARY KEY CHECK (id = 1),
                  content_json TEXT NOT NULL,
                  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                  updated_by INTEGER REFERENCES admin_users(id)
                );
                CREATE TABLE IF NOT EXISTS publish_log (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  release_id TEXT NOT NULL DEFAULT '',
                  status TEXT NOT NULL,
                  message TEXT NOT NULL DEFAULT '',
                  created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );
                """
            )
            row = conn.execute("SELECT content_json FROM content_drafts WHERE id = 1").fetchone()
            if row is None:
                seed_path = self.config.root / "data" / "content.json"
                content = json.loads(seed_path.read_text(encoding="utf-8"))
                conn.execute(
                    "INSERT INTO content_drafts(id, content_json) VALUES (1, ?)",
                    (json.dumps(content, ensure_ascii=False, sort_keys=True),),
                )
                self.sync_structured(conn, content)

    def sync_structured(self, conn, content):
        conn.execute("DELETE FROM variants")
        conn.execute("DELETE FROM vehicles")
        conn.execute("DELETE FROM promotions")
        conn.execute("DELETE FROM articles")
        site = content.get("site", {})
        for order, vehicle in enumerate(content.get("vehicles", [])):
            cur = conn.execute(
                """
                INSERT INTO vehicles(slug, name, category, description, tagline, hero_image,
                  thumbnail, status, display_order, source_url, last_verified_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'published', ?, ?, ?)
                """,
                (
                    vehicle.get("slug", ""),
                    vehicle.get("name", ""),
                    vehicle.get("category", ""),
                    vehicle.get("description", ""),
                    vehicle.get("tagline", ""),
                    vehicle.get("image", ""),
                    vehicle.get("image", ""),
                    order,
                    vehicle.get("officialUrl", ""),
                    site.get("priceVerifiedDate"),
                ),
            )
            specs = {item.get("label", ""): item.get("value", "") for item in vehicle.get("specs", [])}
            for variant in vehicle.get("variants", []):
                conn.execute(
                    """
                    INSERT INTO variants(vehicle_id, name, price_idr, price_region,
                      price_verified_date, specifications, features, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'published')
                    """,
                    (
                        cur.lastrowid,
                        variant.get("name", ""),
                        int(variant.get("price", 0)),
                        site.get("priceRegion", "OTR Jabodetabek"),
                        site.get("priceVerifiedDate"),
                        json.dumps(specs, ensure_ascii=False),
                        json.dumps(vehicle.get("highlights", []), ensure_ascii=False),
                    ),
                )
        for promo in content.get("promotions", []):
            conn.execute(
                """
                INSERT INTO promotions(title, slug, description, image, start_date, end_date, terms, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    promo.get("title", ""),
                    promo.get("slug") or self.slugify(promo.get("title", "promo")),
                    promo.get("description", ""),
                    promo.get("image", ""),
                    promo.get("startDate") or None,
                    promo.get("endDate") or None,
                    promo.get("terms", ""),
                    promo.get("status", "draft"),
                ),
            )
        for article in content.get("articles", []):
            conn.execute(
                """
                INSERT INTO articles(slug, title, summary, body, cover_image, category, publication_date, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'published')
                """,
                (
                    article.get("slug", ""),
                    article.get("title", ""),
                    article.get("summary", ""),
                    "\n\n".join(article.get("body", [])),
                    article.get("image", ""),
                    article.get("category", ""),
                    article.get("date"),
                ),
            )

    @staticmethod
    def slugify(text):
        slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
        return slug or "promo"

    def load_content(self):
        with self.connect() as conn:
            row = conn.execute("SELECT content_json, updated_at FROM content_drafts WHERE id = 1").fetchone()
        return json.loads(row["content_json"]), row["updated_at"]

    def save_content(self, content, user_id, action="save"):
        errors = self.validate_content(content)
        if errors:
            raise ValueError("; ".join(errors))
        payload = json.dumps(content, ensure_ascii=False, sort_keys=True)
        with self.connect() as conn:
            conn.execute(
                "UPDATE content_drafts SET content_json = ?, updated_at = datetime('now'), updated_by = ? WHERE id = 1",
                (payload, user_id),
            )
            conn.execute(
                "INSERT INTO revisions(entity_type, entity_id, revision_data, action) VALUES ('content', 1, ?, ?)",
                (payload, action),
            )
            self.sync_structured(conn, content)

    def validate_content(self, content):
        errors = []
        if not isinstance(content, dict):
            return ["Konten harus berupa objek JSON"]
        for key in ("site", "hero", "popup", "vehicles", "promotions", "articles", "technology"):
            if key not in content:
                errors.append(f"Kunci {key} hilang")
        site = content.get("site", {}) if isinstance(content.get("site"), dict) else {}
        if not re.fullmatch(r"62\d{8,15}", str(site.get("whatsapp", ""))):
            errors.append("Nomor WhatsApp harus format 62 dan hanya angka")
        if site.get("priceVerifiedDate"):
            try:
                date.fromisoformat(str(site["priceVerifiedDate"]))
            except ValueError:
                errors.append("Tanggal verifikasi harga tidak valid")
        for label, image in (
            ("gambar banner", content.get("hero", {}).get("image", "")),
            ("gambar popup", content.get("popup", {}).get("image", "")),
        ):
            if image and not self.safe_image_ref(str(image)):
                errors.append(f"Referensi {label} tidak aman")
        vehicles = content.get("vehicles")
        if not isinstance(vehicles, list) or not vehicles:
            errors.append("Daftar kendaraan kosong")
        else:
            for vehicle in vehicles:
                if not re.fullmatch(r"[a-z0-9-]+", str(vehicle.get("slug", ""))):
                    errors.append("Slug kendaraan tidak valid")
                if not vehicle.get("name"):
                    errors.append("Nama kendaraan kosong")
                for variant in vehicle.get("variants", []):
                    price = variant.get("price")
                    if isinstance(price, bool) or not isinstance(price, int) or price < 0:
                        errors.append(f"Harga varian {variant.get('name', '')} tidak valid")
        for promo in content.get("promotions", []):
            if promo.get("status") not in ("draft", "published", "archived"):
                errors.append("Status promo tidak valid")
            start = promo.get("startDate") or ""
            end = promo.get("endDate") or ""
            try:
                if start:
                    date.fromisoformat(start)
                if end:
                    date.fromisoformat(end)
                if start and end and end < start:
                    errors.append("Tanggal selesai promo sebelum tanggal mulai")
            except ValueError:
                errors.append("Tanggal promo tidak valid")
        return errors

    @staticmethod
    def safe_image_ref(value):
        if value.startswith("https://"):
            return True
        if value.startswith(("assets/", "/")) and ".." not in value and "<" not in value and '"' not in value:
            return not value.lower().endswith((".svg", ".html", ".php", ".js"))
        return False

    def has_admin(self):
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS n FROM admin_users").fetchone()
        return row["n"] > 0

    def create_admin(self, username, password):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username or ""):
            raise ValueError("Username harus 3-32 karakter huruf, angka, titik, strip, atau underscore")
        if len(password or "") < 10:
            raise ValueError("Password minimal 10 karakter")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO admin_users(username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )

    def verify_setup_token(self, token):
        if not self.config.setup_token_hash or not token:
            return False
        return hmac.compare_digest(sha256_hex(token), self.config.setup_token_hash.lower())

    def login_blocked(self, username, ip):
        cutoff = (utcnow() - timedelta(minutes=15)).isoformat(timespec="seconds")
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS n FROM login_attempts
                WHERE username = ? AND ip = ? AND success = 0 AND attempted_at >= ?
                """,
                (username, ip, cutoff),
            ).fetchone()
        return row["n"] >= 5

    def record_login(self, username, ip, success):
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO login_attempts(username, ip, success) VALUES (?, ?, ?)",
                (username, ip, 1 if success else 0),
            )

    def authenticate(self, username, password, ip):
        if self.login_blocked(username, ip):
            raise ValueError("Terlalu banyak percobaan login. Coba lagi 15 menit lagi.")
        with self.connect() as conn:
            user = conn.execute("SELECT * FROM admin_users WHERE username = ?", (username,)).fetchone()
        ok = bool(user and verify_password(password, user["password_hash"]))
        self.record_login(username, ip, ok)
        if not ok:
            raise ValueError("Username atau password salah")
        return user

    def create_session(self, user_id):
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(32)
        expires = (utcnow() + timedelta(hours=SESSION_HOURS)).isoformat(timespec="seconds")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO sessions(token_hash, user_id, csrf_token, expires_at) VALUES (?, ?, ?, ?)",
                (sha256_hex(token), user_id, csrf, expires),
            )
        return token, csrf

    def get_session(self, token):
        if not token:
            return None
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT s.csrf_token, s.expires_at, u.id AS user_id, u.username
                FROM sessions s JOIN admin_users u ON u.id = s.user_id
                WHERE s.token_hash = ?
                """,
                (sha256_hex(token),),
            ).fetchone()
        if not row or row["expires_at"] < iso_now():
            return None
        return row

    def delete_session(self, token):
        if token:
            with self.connect() as conn:
                conn.execute("DELETE FROM sessions WHERE token_hash = ?", (sha256_hex(token),))

    def backup_db(self, label="manual"):
        stamp = utcnow().strftime("%Y%m%d%H%M%S")
        target = self.config.backups_dir / f"cms-{label}-{stamp}.db"
        source = sqlite3.connect(self.config.db_path)
        dest = sqlite3.connect(target)
        try:
            source.backup(dest)
        finally:
            dest.close()
            source.close()
        backups = sorted(self.config.backups_dir.glob("cms-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in backups[10:]:
            old.unlink(missing_ok=True)
        return target

    def log_publish(self, release_id, status, message):
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO publish_log(release_id, status, message) VALUES (?, ?, ?)",
                (release_id, status, message[:1000]),
            )

    def publish(self, user_id):
        content, _ = self.load_content()
        errors = self.validate_content(content)
        if errors:
            raise ValueError("; ".join(errors))
        self.backup_db("pre-publish")
        self.save_content(content, user_id, action="publish-snapshot")
        release_id = utcnow().strftime("%Y%m%d%H%M%S") + "-" + secrets.token_hex(3)
        tmp_data = self.config.data_dir / f"content-{release_id}.json"
        release_tmp = self.config.releases_dir / f".tmp-{release_id}"
        release_dir = self.config.releases_dir / release_id
        try:
            tmp_data.write_text(json.dumps(content, ensure_ascii=False, sort_keys=True), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(self.config.root / "build.py"),
                    "--base",
                    self.config.base,
                    "--out",
                    str(release_tmp),
                    "--data",
                    str(tmp_data),
                ],
                cwd=self.config.root,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError((result.stderr or result.stdout)[-1000:])
            shutil.rmtree(release_tmp / "admin", ignore_errors=True)
            uploads_out = release_tmp / "assets" / "uploads"
            if any(self.config.uploads_dir.iterdir()):
                uploads_out.mkdir(parents=True, exist_ok=True)
                for item in self.config.uploads_dir.iterdir():
                    if item.is_file():
                        shutil.copy2(item, uploads_out / item.name)
            erik_out = release_tmp / "assets" / "erik.jpg"
            if not erik_out.exists():
                for candidate in (
                    self.config.uploads_dir / "erik.jpg",
                    self.config.public_link / "assets" / "erik.jpg",
                    self.config.root / "assets" / "erik.jpg",
                ):
                    if candidate.exists():
                        erik_out.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(candidate, erik_out)
                        break
            index = release_tmp / "index.html"
            if not index.exists() or "popup-data" not in index.read_text(encoding="utf-8"):
                raise RuntimeError("Hasil build tidak lolos pemeriksaan dasar")
            release_tmp.rename(release_dir)
            self.swap_current(release_dir)
            self.log_publish(release_id, "success", "Publish berhasil")
            self.prune_releases()
            return release_id
        except Exception as exc:
            shutil.rmtree(release_tmp, ignore_errors=True)
            self.log_publish(release_id, "failed", str(exc))
            raise
        finally:
            tmp_data.unlink(missing_ok=True)

    def swap_current(self, release_dir):
        current = self.config.releases_dir / "current"
        tmp_link = self.config.releases_dir / f".current-{secrets.token_hex(4)}"
        tmp_link.symlink_to(release_dir.name)
        os.replace(tmp_link, current)
        self.config.public_link.parent.mkdir(parents=True, exist_ok=True)
        public_tmp = self.config.public_link.parent / f".{self.config.public_link.name}-{secrets.token_hex(4)}"
        public_tmp.symlink_to(current)
        os.replace(public_tmp, self.config.public_link)

    def rollback(self):
        releases = self.release_dirs()
        if len(releases) < 2:
            raise ValueError("Belum ada rilis sebelumnya untuk rollback")
        current = self.config.releases_dir / "current"
        current_name = os.readlink(current) if current.is_symlink() else ""
        previous = next((r for r in releases if r.name != current_name), None)
        if previous is None:
            raise ValueError("Belum ada rilis sebelumnya untuk rollback")
        self.swap_current(previous)
        self.log_publish(previous.name, "rollback", "Rollback ke rilis sebelumnya")
        return previous.name

    def release_dirs(self):
        return sorted(
            [p for p in self.config.releases_dir.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

    def prune_releases(self, keep=5):
        current = self.config.releases_dir / "current"
        current_name = os.readlink(current) if current.is_symlink() else ""
        for old in self.release_dirs()[keep:]:
            if old.name != current_name:
                shutil.rmtree(old, ignore_errors=True)

    def save_upload(self, filename, data, alt_text):
        if not data:
            raise ValueError("File kosong")
        if len(data) > self.config.max_upload_bytes:
            raise ValueError("File melebihi batas ukuran")
        kind = self.detect_upload(data)
        if kind is None:
            raise ValueError("Jenis file tidak diizinkan")
        ext, mime = kind
        safe_name = f"media-{utcnow().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(4)}.{ext}"
        target = self.config.uploads_dir / safe_name
        target.write_bytes(data)
        rel = f"assets/uploads/{safe_name}"
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO media(file_path, mime_type, file_size, alt_text, usage_permission) VALUES (?, ?, ?, ?, 'owner')",
                (rel, mime, len(data), alt_text[:200]),
            )
        return rel

    @staticmethod
    def detect_upload(data):
        if data.startswith(b"\xff\xd8\xff"):
            return "jpg", "image/jpeg"
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png", "image/png"
        if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            return "webp", "image/webp"
        if data.startswith(b"%PDF-"):
            return "pdf", "application/pdf"
        return None

    def list_media(self):
        with self.connect() as conn:
            return conn.execute("SELECT * FROM media ORDER BY id DESC LIMIT 50").fetchall()

    def dashboard_data(self):
        with self.connect() as conn:
            last = conn.execute("SELECT * FROM publish_log ORDER BY id DESC LIMIT 1").fetchone()
            revisions = conn.execute("SELECT id, action, created_at FROM revisions ORDER BY id DESC LIMIT 5").fetchall()
        return last, revisions


def parse_multipart(body, content_type):
    match = re.search(r"boundary=([^;]+)", content_type or "")
    if not match:
        raise ValueError("Boundary upload tidak ditemukan")
    boundary = match.group(1).strip().strip('"').encode()
    fields = {}
    file_data = None
    file_name = ""
    for part in body.split(b"--" + boundary):
        if b"\r\n\r\n" not in part:
            continue
        header, data = part.split(b"\r\n\r\n", 1)
        data = data.rstrip(b"\r\n")
        header_text = header.decode("utf-8", "ignore")
        name_match = re.search(r'name="([^"]+)"', header_text)
        if not name_match:
            continue
        name = name_match.group(1)
        filename_match = re.search(r'filename="([^"]*)"', header_text)
        if filename_match and filename_match.group(1):
            file_name = filename_match.group(1)
            file_data = data
            fields[name] = file_name
        else:
            fields[name] = data.decode("utf-8", "ignore")
    return fields, file_name, file_data


class Handler(BaseHTTPRequestHandler):
    server_version = "ERS-CMS"
    sys_version = ""

    @property
    def cms(self):
        return self.server.cms

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def client_ip(self):
        forwarded = self.headers.get("X-Forwarded-For", "")
        return forwarded.split(",")[0].strip() or self.client_address[0]

    def session(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        morsel = cookie.get("ers_cms_session")
        token = morsel.value if morsel else ""
        return token, self.cms.get_session(token)

    def send_html(self, body, status=HTTPStatus.OK, headers=None):
        payload = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def redirect(self, path, headers=None):
        if not path.startswith(("http://", "https://", "/")):
            segments = [part for part in urlparse(self.path).path.split("/") if part]
            prefix = "../" * (len(segments) - 1) if len(segments) > 1 else ""
            path = prefix + path
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", path)
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()

    def cookie_header(self, token, clear=False):
        parts = [f"ers_cms_session={'' if clear else token}", f"Path={self.cms.config.cookie_path}", "HttpOnly", "SameSite=Lax"]
        if self.cms.config.secure_cookie:
            parts.append("Secure")
        parts.append("Max-Age=0" if clear else f"Max-Age={SESSION_HOURS * 3600}")
        return {"Set-Cookie": "; ".join(parts)}

    def layout(self, title, body, session=None):
        nav = ""
        if session:
            nav = """
            <nav class="nav">
              <a href="dashboard">Dashboard</a><a href="settings">Pengaturan</a><a href="prices">Harga</a>
              <a href="hero">Banner</a><a href="popup">Popup</a><a href="promotions">Promo</a>
              <a href="media">Media</a><a href="publish">Publish</a>
              <form method="post" action="logout"><input type="hidden" name="csrf" value="{csrf}"><button>Keluar</button></form>
            </nav>""".format(csrf=esc(session["csrf_token"]))
        return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{esc(title)} — CMS Staging Subaru</title><style>
body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:0;background:#f3f5f7;color:#17212b}}
.wrap{{max-width:980px;margin:0 auto;padding:24px}} .card{{background:#fff;border:1px solid #dfe3e8;border-radius:6px;padding:22px;margin:18px 0}}
.nav{{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:16px 0}} .nav a{{color:#013369;font-weight:600}}
label{{display:grid;gap:6px;font-weight:600;margin:12px 0}} input,textarea,select{{font:inherit;padding:10px;border:1px solid #cfd6de;border-radius:4px}}
button,.btn{{background:#013369;color:#fff;border:0;border-radius:4px;padding:10px 16px;font:inherit;font-weight:700;cursor:pointer;text-decoration:none;display:inline-block}}
.btn.secondary{{background:#fff;color:#013369;border:1px solid #013369}} .error{{background:#fdecec;border:1px solid #e5a3a3;padding:12px;border-radius:4px}}
.ok{{background:#eaf7ee;border:1px solid #9fd3ae;padding:12px;border-radius:4px}} table{{width:100%;border-collapse:collapse}} td,th{{border-bottom:1px solid #e5e9ee;padding:8px;text-align:left}}
.note{{color:#5b6875}} .row{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
</style></head><body><main class="wrap"><h1>{esc(title)}</h1>{nav}{body}</main></body></html>"""

    def csrf_input(self, session):
        return f'<input type="hidden" name="csrf" value="{esc(session["csrf_token"])}">'

    def require_auth(self):
        token, session = self.session()
        if not session:
            self.redirect("setup" if not self.cms.has_admin() else "login")
            return None
        return session

    def check_csrf(self, session, fields):
        if not hmac.compare_digest(str(fields.get("csrf", "")), session["csrf_token"]):
            raise ValueError("Token keamanan tidak valid. Muat ulang halaman.")

    def read_body(self, limit):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length < 0 or length > limit:
            raise ValueError("Ukuran permintaan terlalu besar")
        return self.rfile.read(length) if length else b""

    def read_form(self):
        body = self.read_body(MAX_FORM_BYTES)
        parsed = parse_qs(body.decode("utf-8", "ignore"), keep_blank_values=True)
        return {key: values[-1] if values else "" for key, values in parsed.items()}

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        try:
            if path in ("/", "/dashboard"):
                session = self.require_auth()
                if session:
                    self.dashboard(session)
            elif path == "/setup":
                self.setup_page()
            elif path == "/login":
                self.login_page()
            elif path == "/settings":
                session = self.require_auth()
                if session:
                    self.settings_page(session)
            elif path == "/prices":
                session = self.require_auth()
                if session:
                    self.prices_page(session)
            elif path == "/hero":
                session = self.require_auth()
                if session:
                    self.hero_page(session)
            elif path == "/popup":
                session = self.require_auth()
                if session:
                    self.popup_page(session)
            elif path == "/promotions":
                session = self.require_auth()
                if session:
                    self.promotions_page(session)
            elif path == "/media":
                session = self.require_auth()
                if session:
                    self.media_page(session)
            elif path == "/publish":
                session = self.require_auth()
                if session:
                    self.publish_page(session)
            elif path == "/backup/download":
                session = self.require_auth()
                if session:
                    self.backup_download()
            else:
                self.send_html(self.layout("Tidak ditemukan", '<div class="card">Halaman tidak ditemukan.</div>'), HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self.error_page(exc)

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        try:
            if path == "/setup":
                self.setup_submit()
            elif path == "/login":
                self.login_submit()
            elif path == "/media/upload":
                session = self.require_auth()
                if session:
                    self.media_upload(session)
            else:
                session = self.require_auth()
                if not session:
                    return
                fields = self.read_form()
                self.check_csrf(session, fields)
                if path == "/logout":
                    token, _ = self.session()
                    self.cms.delete_session(token)
                    self.redirect("login", self.cookie_header("", clear=True))
                elif path == "/settings":
                    self.settings_submit(session, fields)
                elif path == "/prices":
                    self.prices_submit(session, fields)
                elif path == "/hero":
                    self.hero_submit(session, fields)
                elif path == "/popup":
                    self.popup_submit(session, fields)
                elif path == "/promotions/add":
                    self.promotion_add(session, fields)
                elif path == "/promotions/delete":
                    self.promotion_delete(session, fields)
                elif path == "/media/use-popup":
                    self.media_use_popup(session, fields)
                elif path == "/publish":
                    release = self.cms.publish(session["user_id"])
                    self.redirect(f"publish?msg={quote('Publish berhasil: ' + release)}")
                elif path == "/rollback":
                    release = self.cms.rollback()
                    self.redirect(f"publish?msg={quote('Rollback berhasil: ' + release)}")
                else:
                    self.send_html(self.layout("Tidak ditemukan", '<div class="card">Halaman tidak ditemukan.</div>', session), HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self.error_page(exc)

    def error_page(self, exc):
        self.send_html(self.layout("Terjadi kesalahan", f'<div class="error">{esc(exc)}</div><p><a href="dashboard">Kembali</a></p>'), HTTPStatus.BAD_REQUEST)

    def message_html(self):
        query = parse_qs(urlparse(self.path).query)
        msg = query.get("msg", [""])[-1]
        return f'<div class="ok">{esc(msg)}</div>' if msg else ""

    def setup_page(self, error=""):
        if self.cms.has_admin():
            self.redirect("login")
            return
        err = f'<div class="error">{esc(error)}</div>' if error else ""
        body = f"""{err}<form class="card" method="post" action="setup">
        <p>Buat akun admin pertama untuk CMS staging ini.</p>
        <label>Kode setup <input name="token" required autocomplete="one-time-code"></label>
        <label>Username <input name="username" required autocomplete="username"></label>
        <label>Password <input name="password" type="password" required autocomplete="new-password"></label>
        <label>Ulangi password <input name="password2" type="password" required autocomplete="new-password"></label>
        <button>Buat Admin</button></form>"""
        self.send_html(self.layout("Setup Admin", body))

    def setup_submit(self):
        if self.cms.has_admin():
            self.redirect("login")
            return
        fields = self.read_form()
        if not self.cms.verify_setup_token(fields.get("token", "")):
            self.setup_page("Kode setup tidak valid")
            return
        if fields.get("password") != fields.get("password2"):
            self.setup_page("Password tidak sama")
            return
        self.cms.create_admin(fields.get("username", "").strip(), fields.get("password", ""))
        self.redirect("login?msg=" + quote("Admin berhasil dibuat. Silakan login."))

    def login_page(self, error=""):
        if not self.cms.has_admin():
            self.redirect("setup")
            return
        err = f'<div class="error">{esc(error)}</div>' if error else ""
        body = f"""{self.message_html()}{err}<form class="card" method="post" action="login">
        <label>Username <input name="username" required autocomplete="username"></label>
        <label>Password <input name="password" type="password" required autocomplete="current-password"></label>
        <button>Login</button></form>"""
        self.send_html(self.layout("Login CMS", body))

    def login_submit(self):
        fields = self.read_form()
        try:
            user = self.cms.authenticate(fields.get("username", "").strip(), fields.get("password", ""), self.client_ip())
        except ValueError as exc:
            self.login_page(str(exc))
            return
        token, _ = self.cms.create_session(user["id"])
        self.redirect("dashboard", self.cookie_header(token))

    def dashboard(self, session):
        content, updated = self.cms.load_content()
        last, revisions = self.cms.dashboard_data()
        last_text = f"{last['status']} — {last['release_id']} — {last['created_at']}" if last else "Belum pernah publish dari CMS"
        rev_rows = "".join(f"<tr><td>{r['id']}</td><td>{esc(r['action'])}</td><td>{esc(r['created_at'])}</td></tr>" for r in revisions)
        body = f"""{self.message_html()}<div class="card"><p>Login sebagai <strong>{esc(session['username'])}</strong>.</p>
        <p>Draft terakhir diubah: {esc(updated)}</p><p>Publish terakhir: {esc(last_text)}</p>
        <p>Model: {len(content.get('vehicles', []))} · Promo tersimpan: {len(content.get('promotions', []))} · Popup: {'aktif' if content.get('popup', {}).get('enabled') else 'nonaktif'}</p>
        <div class="row"><a class="btn" href="publish">Publish Staging</a><a class="btn secondary" href="backup/download">Unduh Backup Database</a></div></div>
        <div class="card"><h2>Revisi terakhir</h2><table><tr><th>ID</th><th>Aksi</th><th>Waktu</th></tr>{rev_rows}</table></div>"""
        self.send_html(self.layout("Dashboard CMS", body, session))

    def settings_page(self, session):
        content, _ = self.cms.load_content()
        site = content["site"]
        body = f"""{self.message_html()}<form class="card" method="post" action="settings">{self.csrf_input(session)}
        <label>Nama sales <input name="salesName" value="{esc(site.get('salesName'))}"></label>
        <label>Nomor WhatsApp (62...) <input name="whatsapp" value="{esc(site.get('whatsapp'))}" inputmode="numeric"></label>
        <label>Nama dealer <input name="dealer" value="{esc(site.get('dealer'))}"></label>
        <label>Alamat <input name="address" value="{esc(site.get('address'))}"></label>
        <label>Tanggal verifikasi harga <input type="date" name="priceVerifiedDate" value="{esc(site.get('priceVerifiedDate'))}"></label>
        <button>Simpan Draft</button></form>"""
        self.send_html(self.layout("Pengaturan Situs", body, session))

    def settings_submit(self, session, fields):
        content, _ = self.cms.load_content()
        for key in ("salesName", "dealer", "address", "priceVerifiedDate"):
            content["site"][key] = fields.get(key, "").strip()
        content["site"]["whatsapp"] = re.sub(r"\D", "", fields.get("whatsapp", ""))
        self.cms.save_content(content, session["user_id"], "settings")
        self.redirect("settings?msg=" + quote("Pengaturan disimpan sebagai draft."))

    def prices_page(self, session):
        content, _ = self.cms.load_content()
        rows = []
        for vi, vehicle in enumerate(content["vehicles"]):
            for xi, variant in enumerate(vehicle["variants"]):
                rows.append(
                    f"<tr><td>{esc(vehicle['name'] if xi == 0 else '')}</td><td>{esc(variant['name'])}</td>"
                    f"<td><input type='number' min='0' step='100000' name='price_{vi}_{xi}' value='{int(variant['price'])}'></td></tr>"
                )
        body = f"""{self.message_html()}<form class="card" method="post" action="prices">{self.csrf_input(session)}
        <p class="note">Harga dalam Rupiah tanpa titik. Perbarui tanggal verifikasi setelah mengubah harga.</p>
        <table><tr><th>Model</th><th>Varian</th><th>Harga</th></tr>{''.join(rows)}</table>
        <label>Tanggal verifikasi harga <input type="date" name="priceVerifiedDate" value="{esc(content['site'].get('priceVerifiedDate'))}"></label>
        <button>Simpan Harga</button></form>"""
        self.send_html(self.layout("Editor Harga", body, session))

    def prices_submit(self, session, fields):
        content, _ = self.cms.load_content()
        for vi, vehicle in enumerate(content["vehicles"]):
            for xi, variant in enumerate(vehicle["variants"]):
                raw = fields.get(f"price_{vi}_{xi}", "")
                if not raw.isdigit():
                    raise ValueError("Harga harus angka")
                variant["price"] = int(raw)
        content["site"]["priceVerifiedDate"] = fields.get("priceVerifiedDate", content["site"].get("priceVerifiedDate", ""))
        self.cms.save_content(content, session["user_id"], "prices")
        self.redirect("prices?msg=" + quote("Harga disimpan sebagai draft."))

    def hero_page(self, session):
        content, _ = self.cms.load_content()
        hero = content["hero"]
        body = f"""{self.message_html()}<form class="card" method="post" action="hero">{self.csrf_input(session)}
        <label>Judul <input name="title" value="{esc(hero.get('title'))}"></label>
        <label>Deskripsi <textarea name="description" rows="3">{esc(hero.get('description'))}</textarea></label>
        <label>URL/path gambar <input name="image" value="{esc(hero.get('image'))}"></label>
        <button>Simpan Banner</button></form>"""
        self.send_html(self.layout("Banner Beranda", body, session))

    def hero_submit(self, session, fields):
        content, _ = self.cms.load_content()
        for key in ("title", "description", "image"):
            content["hero"][key] = fields.get(key, "").strip()
        self.cms.save_content(content, session["user_id"], "hero")
        self.redirect("hero?msg=" + quote("Banner disimpan sebagai draft."))

    def popup_page(self, session):
        content, _ = self.cms.load_content()
        popup = content.get("popup", {})
        checked = "checked" if popup.get("enabled") else ""
        body = f"""{self.message_html()}<form class="card" method="post" action="popup">{self.csrf_input(session)}
        <p class="note">Jika gambar terisi, popup tampil sebagai gambar penuh dan klik gambar membuka WhatsApp.</p>
        <label><span><input type="checkbox" name="enabled" value="1" {checked} style="width:auto"> Aktifkan popup</span></label>
        <label>Judul/teks alternatif gambar <input name="title" value="{esc(popup.get('title'))}"></label>
        <label>Teks cadangan jika gambar kosong <textarea name="text" rows="3">{esc(popup.get('text'))}</textarea></label>
        <label>URL/path gambar <input name="image" value="{esc(popup.get('image'))}"></label>
        <label>Label aksesibilitas/CTA <input name="ctaLabel" value="{esc(popup.get('ctaLabel'))}"></label>
        <label>Pesan WhatsApp <textarea name="ctaMessage" rows="3">{esc(popup.get('ctaMessage'))}</textarea></label>
        <button>Simpan Popup</button></form>"""
        self.send_html(self.layout("Popup Info Terbaru", body, session))

    def popup_submit(self, session, fields):
        content, _ = self.cms.load_content()
        content["popup"] = {
            "enabled": fields.get("enabled") == "1",
            "title": fields.get("title", "").strip(),
            "text": fields.get("text", "").strip(),
            "image": fields.get("image", "").strip(),
            "ctaLabel": fields.get("ctaLabel", "Chat WhatsApp").strip() or "Chat WhatsApp",
            "ctaMessage": fields.get("ctaMessage", "").strip(),
        }
        self.cms.save_content(content, session["user_id"], "popup")
        self.redirect("popup?msg=" + quote("Popup disimpan sebagai draft."))

    def promotions_page(self, session):
        content, _ = self.cms.load_content()
        items = []
        for idx, promo in enumerate(content.get("promotions", [])):
            items.append(
                f"<tr><td>{esc(promo.get('title'))}</td><td>{esc(promo.get('status'))}</td><td>{esc(promo.get('startDate'))} s/d {esc(promo.get('endDate'))}</td>"
                f"<td><form method='post' action='promotions/delete'>{self.csrf_input(session)}<input type='hidden' name='index' value='{idx}'><button>Hapus</button></form></td></tr>"
            )
        body = f"""{self.message_html()}<form class="card" method="post" action="promotions/add">{self.csrf_input(session)}
        <h2>Tambah Promo</h2><p class="note">Hanya tambahkan promo dengan syarat dan periode yang sudah terverifikasi.</p>
        <label>Judul <input name="title" required></label><label>Deskripsi <textarea name="description" rows="2"></textarea></label>
        <label>Tanggal mulai <input type="date" name="startDate"></label><label>Tanggal selesai <input type="date" name="endDate"></label>
        <label>Syarat & ketentuan <textarea name="terms" rows="2"></textarea></label>
        <label>Status <select name="status"><option value="draft">Draft</option><option value="published">Published</option><option value="archived">Archived</option></select></label>
        <button>Tambah Promo</button></form><div class="card"><h2>Promo Tersimpan</h2><table><tr><th>Judul</th><th>Status</th><th>Periode</th><th></th></tr>{''.join(items)}</table></div>"""
        self.send_html(self.layout("Promo", body, session))

    def promotion_add(self, session, fields):
        content, _ = self.cms.load_content()
        title = fields.get("title", "").strip()
        if not title:
            raise ValueError("Judul promo wajib diisi")
        content.setdefault("promotions", []).append(
            {
                "id": f"promo-{int(time.time())}",
                "title": title,
                "slug": CMS.slugify(title),
                "description": fields.get("description", "").strip(),
                "startDate": fields.get("startDate", ""),
                "endDate": fields.get("endDate", ""),
                "terms": fields.get("terms", "").strip(),
                "status": fields.get("status", "draft"),
            }
        )
        self.cms.save_content(content, session["user_id"], "promotion-add")
        self.redirect("promotions?msg=" + quote("Promo disimpan sebagai draft."))

    def promotion_delete(self, session, fields):
        content, _ = self.cms.load_content()
        idx = int(fields.get("index", "-1"))
        promos = content.get("promotions", [])
        if idx < 0 or idx >= len(promos):
            raise ValueError("Promo tidak ditemukan")
        del promos[idx]
        self.cms.save_content(content, session["user_id"], "promotion-delete")
        self.redirect("promotions?msg=" + quote("Promo dihapus dari draft."))

    def media_page(self, session):
        rows = []
        for item in self.cms.list_media():
            rows.append(
                f"<tr><td>{esc(item['file_path'])}</td><td>{esc(item['mime_type'])}</td><td>{esc(item['alt_text'])}</td>"
                f"<td><form method='post' action='media/use-popup'>{self.csrf_input(session)}<input type='hidden' name='path' value='{esc(item['file_path'])}'><button>Pakai untuk Popup</button></form></td></tr>"
            )
        body = f"""{self.message_html()}<form class="card" method="post" action="media/upload" enctype="multipart/form-data">{self.csrf_input(session)}
        <p class="note">Format aman: JPG, PNG, WebP, atau PDF. Maksimal 5 MB. SVG dan file executable ditolak.</p>
        <label>File <input type="file" name="file" accept=".jpg,.jpeg,.png,.webp,.pdf" required></label>
        <label>Teks alternatif <input name="alt"></label><button>Upload Media</button></form>
        <div class="card"><h2>Media</h2><table><tr><th>Path</th><th>Tipe</th><th>Alt</th><th></th></tr>{''.join(rows)}</table></div>"""
        self.send_html(self.layout("Media", body, session))

    def media_upload(self, session):
        body = self.read_body(self.cms.config.max_upload_bytes + MAX_FORM_BYTES)
        fields, filename, data = parse_multipart(body, self.headers.get("Content-Type", ""))
        self.check_csrf(session, fields)
        if not filename or data is None:
            raise ValueError("File upload tidak ditemukan")
        rel = self.cms.save_upload(filename, data, fields.get("alt", ""))
        self.redirect("media?msg=" + quote("Media terupload: " + rel))

    def media_use_popup(self, session, fields):
        path = fields.get("path", "")
        if not self.cms.safe_image_ref(path):
            raise ValueError("Path media tidak aman")
        content, _ = self.cms.load_content()
        content["popup"]["image"] = path
        content["popup"]["enabled"] = True
        self.cms.save_content(content, session["user_id"], "popup-media")
        self.redirect("media?msg=" + quote("Gambar popup diperbarui di draft."))

    def publish_page(self, session):
        last, revisions = self.cms.dashboard_data()
        last_text = f"{last['status']} — {last['release_id']} — {last['created_at']} — {last['message']}" if last else "Belum pernah publish dari CMS"
        body = f"""{self.message_html()}<div class="card"><p>Publish akan memvalidasi draft, membuat backup database, membangun HTML statis, lalu menukar rilis staging secara atomik. Jika build gagal, rilis publik terakhir tetap dipertahankan.</p>
        <p>Publish terakhir: {esc(last_text)}</p><div class="row">
        <form method="post" action="publish">{self.csrf_input(session)}<button>Publish ke Staging</button></form>
        <form method="post" action="rollback">{self.csrf_input(session)}<button>Rollback Rilis Sebelumnya</button></form>
        <a class="btn secondary" href="backup/download">Unduh Backup Database</a></div></div>"""
        self.send_html(self.layout("Publish", body, session))

    def backup_download(self):
        target = self.cms.backup_db("manual")
        payload = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Disposition", f'attachment; filename="{target.name}"')
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        self.wfile.write(payload)


def make_server(config):
    cms = CMS(config)
    server = ThreadingHTTPServer((config.host, config.port), Handler)
    server.cms = cms
    return server


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    command = argv[0] if argv else "serve"
    config = Config.from_env()
    if command == "init":
        CMS(config)
        print("CMS database initialized")
        return 0
    if command == "backup":
        target = CMS(config).backup_db("scheduled")
        print(target)
        return 0
    if command == "serve":
        server = make_server(config)
        print(f"CMS staging listening on http://{config.host}:{config.port}", flush=True)
        server.serve_forever()
        return 0
    print("Usage: cms.py [serve|init|backup]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
