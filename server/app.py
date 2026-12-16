"""LumiDesk Tanıtım/İndirme Sitesi + Shopier OSB Webhook + Otomatik E-posta & Lisans API Sunucusu."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(Path(__file__).resolve().parent / ".env")

from lumidesk.licensing import (  # noqa: E402
    DEFAULT_SIGNING_SECRET,
    generate_license_key,
    normalize_key,
    verify_key_offline,
)
from server.emailer import send_license_email  # noqa: E402

SERVER_DIR = Path(__file__).resolve().parent
WEB_DIR = SERVER_DIR / "web"
ASSETS_DIR = PROJECT_ROOT / "lumidesk" / "assets"
LOCAL_EXE = PROJECT_ROOT / "dist" / "LumiDesk.exe"
LOCAL_ZIP = PROJECT_ROOT / "dist" / "LumiDesk_Windows_v2.0.zip"

DB_PATH = Path(os.environ.get("LUMIDESK_DB_PATH", str(SERVER_DIR / "licenses.db")))
SHOPIER_OSB_USERNAME = os.environ.get("SHOPIER_OSB_USERNAME", "").strip()
SHOPIER_OSB_KEY = os.environ.get("SHOPIER_OSB_KEY", "").strip()
SHOPIER_5PC_PRODUCT_ID = os.environ.get("SHOPIER_5PC_PRODUCT_ID", "54304646").strip()
SHOPIER_5PC_MIN_PRICE = float(os.environ.get("SHOPIER_5PC_MIN_PRICE", "200"))
LICENSE_SECRET = os.environ.get("LUMIDESK_LICENSE_SECRET", DEFAULT_SIGNING_SECRET)
DOWNLOAD_URL = os.environ.get("LUMIDESK_DOWNLOAD_URL", "").strip()

app = FastAPI(title="LumiDesk Web, Shopier & License API", version="2.0.0")

if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS licenses (
            license_key TEXT PRIMARY KEY,
            order_id TEXT UNIQUE,
            buyer_email TEXT NOT NULL,
            buyer_name TEXT DEFAULT '',
            plan TEXT NOT NULL,
            max_devices INTEGER NOT NULL,
            email_status TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            revoked INTEGER DEFAULT 0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS activations (
            license_key TEXT NOT NULL,
            machine_id TEXT NOT NULL,
            activated_at TEXT NOT NULL,
            PRIMARY KEY (license_key, machine_id)
        )
        """
    )
    conn.commit()
    return conn


def verify_shopier_signature(res_b64: str, signature_hash: str) -> bool:
    """Shopier OSB HMAC-SHA256 imzasını doğrular."""
    if not SHOPIER_OSB_USERNAME or not SHOPIER_OSB_KEY:
        return os.environ.get("ALLOW_UNSIGNED_LOCAL_TEST", "1") == "1"
    expected = hmac.new(
        SHOPIER_OSB_KEY.encode("utf-8"),
        f"{res_b64}{SHOPIER_OSB_USERNAME}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected.lower(), signature_hash.strip().lower())


def detect_plan_from_order(order: dict) -> tuple[str, int]:
    """Shopier sipariş verisinden 1 PC mi 5 PC mi olduğunu tespit eder."""
    products = order.get("productlist") or order.get("products") or []
    if isinstance(products, list):
        for item in products:
            pid = str(item.get("productid") or item.get("id") or "")
            name = str(item.get("name") or item.get("title") or "").lower()
            if (SHOPIER_5PC_PRODUCT_ID and pid == SHOPIER_5PC_PRODUCT_ID) or "5 pc" in name or "5pc" in name:
                return ("5pc", 5)

    try:
        price = float(str(order.get("price") or "0").replace(",", "."))
        if price >= SHOPIER_5PC_MIN_PRICE:
            return ("5pc", 5)
    except ValueError:
        pass
    return ("1pc", 1)


@app.get("/", response_class=HTMLResponse)
def landing_page() -> HTMLResponse:
    """LumiDesk tanıtım ve indirme web sitesi."""
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        return HTMLResponse("<h1>LumiDesk API Aktif</h1>")
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/download")
def download_windows():
    """Windows için LumiDesk.exe / .zip indirme yönlendirmesi."""
    if DOWNLOAD_URL:
        return RedirectResponse(url=DOWNLOAD_URL, status_code=302)
    if LOCAL_EXE.exists():
        return FileResponse(
            path=str(LOCAL_EXE),
            filename="LumiDesk.exe",
            media_type="application/octet-stream",
        )
    if LOCAL_ZIP.exists():
        return FileResponse(
            path=str(LOCAL_ZIP),
            filename="LumiDesk_Windows_v2.0.zip",
            media_type="application/zip",
        )
    raise HTTPException(
        status_code=503,
        detail="Indirme baglantisi henuz tanimlanmamis (LUMIDESK_DOWNLOAD_URL ayarlayin).",
    )


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "LumiDesk Web, Shopier & License API",
        "download_configured": bool(DOWNLOAD_URL or LOCAL_EXE.exists()),
        "shopier_osb_configured": bool(SHOPIER_OSB_USERNAME and SHOPIER_OSB_KEY),
    }


@app.post("/webhook/shopier", response_class=PlainTextResponse)
def shopier_osb_webhook(
    res: str = Form(...),
    hash: str = Form(...),  # noqa: A002
) -> str:
    """
    Shopier Otomatik Sipariş Bildirimi (OSB) uç noktası.
    Ödeme onaylanınca otomatik LUMI-... anahtarı üretir ve müşteriye mail atar.
    """
    if not verify_shopier_signature(res, hash):
        raise HTTPException(status_code=403, detail="Invalid Shopier OSB signature")

    try:
        raw_json = base64.b64decode(res).decode("utf-8")
        order = json.loads(raw_json)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid payload: {exc}") from exc

    order_id = str(order.get("orderid") or order.get("order_id") or "")
    buyer_email = str(order.get("email") or "").strip()
    buyer_name = str(order.get("buyername") or order.get("firstname") or "").strip()

    if not buyer_email:
        raise HTTPException(status_code=400, detail="Missing buyer email")

    plan, max_devices = detect_plan_from_order(order)
    conn = get_db()
    try:
        if order_id:
            existing = conn.execute(
                "SELECT license_key, plan FROM licenses WHERE order_id = ?", (order_id,)
            ).fetchone()
            if existing:
                return "success"

        key = generate_license_key(plan=plan, secret=LICENSE_SECRET)
        ok_mail, mail_info = send_license_email(
            to_email=buyer_email,
            license_key=key,
            plan=plan,
            buyer_name=buyer_name,
            order_id=order_id,
        )
        now_iso = datetime.now(timezone.utc).isoformat()
        conn.execute(
            """
            INSERT INTO licenses (license_key, order_id, buyer_email, buyer_name, plan, max_devices, email_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (key, order_id or None, buyer_email, buyer_name, plan, max_devices, f"{ok_mail}:{mail_info}", now_iso),
        )
        conn.commit()
    finally:
        conn.close()

    return "success"


class ActivateRequest(BaseModel):
    license_key: str
    machine_id: str


@app.post("/api/activate")
def activate_key(req: ActivateRequest) -> dict:
    """Masaüstü uygulamasından gelen lisans anahtarını doğrular ve cihaz limitini uygular."""
    clean_key = normalize_key(req.license_key)
    machine_id = req.machine_id.strip()[:64]
    if not clean_key or not machine_id:
        raise HTTPException(status_code=400, detail={"valid": False, "error": "invalid_format"})

    conn = get_db()
    try:
        row = conn.execute(
            "SELECT license_key, plan, max_devices, revoked FROM licenses WHERE license_key = ?",
            (clean_key,),
        ).fetchone()

        if row is None:
            offline = verify_key_offline(clean_key, secret=LICENSE_SECRET)
            if not offline.valid:
                return {"valid": False, "error": "invalid_key"}
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO licenses (license_key, order_id, buyer_email, buyer_name, plan, max_devices, email_status, created_at)
                VALUES (?, NULL, 'manual@lumidesk.app', 'Manual', ?, ?, 'manual', ?)
                """,
                (clean_key, offline.plan, offline.max_devices, now_iso),
            )
            conn.commit()
            plan, max_devices, revoked = offline.plan, offline.max_devices, 0
        else:
            plan, max_devices, revoked = row["plan"], row["max_devices"], row["revoked"]

        if revoked:
            return {"valid": False, "error": "revoked"}

        acts = conn.execute(
            "SELECT machine_id FROM activations WHERE license_key = ?", (clean_key,)
        ).fetchall()
        machines = {r["machine_id"] for r in acts}

        if machine_id not in machines:
            if len(machines) >= max_devices:
                return {
                    "valid": False,
                    "error": "device_limit",
                    "max_devices": max_devices,
                    "used_devices": len(machines),
                }
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "INSERT INTO activations (license_key, machine_id, activated_at) VALUES (?, ?, ?)",
                (clean_key, machine_id, now_iso),
            )
            conn.commit()
            machines.add(machine_id)

        return {
            "valid": True,
            "plan": plan,
            "max_devices": max_devices,
            "used_devices": len(machines),
        }
    finally:
        conn.close()
