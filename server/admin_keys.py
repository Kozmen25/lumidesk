"""LumiDesk Yönetici Lisans Aracı: Anahtar üretme, listeleme ve Shopier webhook test etme."""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent / ".env")

from lumidesk.licensing import DEFAULT_SIGNING_SECRET, generate_license_key  # noqa: E402
from server.app import get_db  # noqa: E402
from server.emailer import send_license_email  # noqa: E402

SECRET = os.environ.get("LUMIDESK_LICENSE_SECRET", DEFAULT_SIGNING_SECRET)


def cmd_generate(args) -> None:
    plan = "5pc" if args.plan == "5pc" else "1pc"
    max_dev = 5 if plan == "5pc" else 1
    key = generate_license_key(plan=plan, secret=SECRET)
    now_iso = datetime.now(timezone.utc).isoformat()

    mail_status = "skipped"
    if args.send_email and args.email:
        ok, info = send_license_email(args.email, key, plan, buyer_name=args.name or "")
        mail_status = f"{ok}:{info}"

    conn = get_db()
    conn.execute(
        """
        INSERT INTO licenses (license_key, order_id, buyer_email, buyer_name, plan, max_devices, email_status, created_at)
        VALUES (?, NULL, ?, ?, ?, ?, ?, ?)
        """,
        (key, args.email or "owner@lumidesk.app", args.name or "Owner", plan, max_dev, mail_status, now_iso),
    )
    conn.commit()
    conn.close()
    print(f"Lisans Anahtari Uretildi: {key}  (Plan: {plan}, Max PC: {max_dev}, Mail: {mail_status})")


def cmd_list(_args) -> None:
    conn = get_db()
    rows = conn.execute(
        """
        SELECT l.license_key, l.plan, l.max_devices, l.buyer_email, l.order_id, l.created_at,
               (SELECT COUNT(*) FROM activations a WHERE a.license_key = l.license_key) AS used
        FROM licenses l
        ORDER BY l.created_at DESC
        """
    ).fetchall()
    conn.close()
    if not rows:
        print("Henuz kayitli lisans yok.")
        return
    for r in rows:
        print(
            f"{r['license_key']} | {r['plan']} ({r['used']}/{r['max_devices']} PC) | "
            f"{r['buyer_email']} | order={r['order_id'] or '-'}"
        )


def cmd_simulate_shopier(args) -> None:
    order = {
        "orderid": args.order_id,
        "email": args.email,
        "buyername": args.name,
        "price": "249.00" if args.plan == "5pc" else "149.00",
        "productlist": [{"productid": "TEST5" if args.plan == "5pc" else "TEST1", "name": f"LumiDesk {args.plan.upper()}"}],
    }
    res_b64 = base64.b64encode(json.dumps(order).encode("utf-8")).decode("utf-8")
    osb_user = os.environ.get("SHOPIER_OSB_USERNAME", "testuser")
    osb_key = os.environ.get("SHOPIER_OSB_KEY", "testkey")
    sig = hmac.new(osb_key.encode("utf-8"), f"{res_b64}{osb_user}".encode("utf-8"), hashlib.sha256).hexdigest()

    data = urllib.parse.urlencode({"res": res_b64, "hash": sig}).encode("utf-8")
    req = urllib.request.Request(f"{args.url.rstrip('/')}/webhook/shopier", data=data, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        print("Webhook yaniti:", resp.status, resp.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="LumiDesk Lisans & Shopier Yonetici Araci")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("generate", help="Yeni lisans anahtari uret")
    p_gen.add_argument("--plan", choices=["1pc", "5pc"], default="1pc")
    p_gen.add_argument("--email", default="owner@lumidesk.app")
    p_gen.add_argument("--name", default="")
    p_gen.add_argument("--send-email", action="store_true")
    p_gen.set_defaults(func=cmd_generate)

    p_list = sub.add_parser("list", help="Tum lisanslari listele")
    p_list.set_defaults(func=cmd_list)

    p_sim = sub.add_parser("simulate-shopier", help="Shopier OSB odeme bildirimini test et")
    p_sim.add_argument("--url", default="http://127.0.0.1:8787")
    p_sim.add_argument("--email", required=True)
    p_sim.add_argument("--name", default="Test Musteri")
    p_sim.add_argument("--plan", choices=["1pc", "5pc"], default="5pc")
    p_sim.add_argument("--order-id", default="SHP-TEST-1001")
    p_sim.set_defaults(func=cmd_simulate_shopier)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
