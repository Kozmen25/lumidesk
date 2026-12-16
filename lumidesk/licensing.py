"""LumiDesk lisans doğrulama motoru (Çevrimiçi API + Çevrimdışı HMAC-SHA256 imza kontrolü)."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import platform
import secrets
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass

# Üretimde sunucu .env dosyasındaki LUMIDESK_LICENSE_SECRET ile aynı olmalıdır.
DEFAULT_SIGNING_SECRET = os.environ.get(
    "LUMIDESK_LICENSE_SECRET",
    "LUMIDESK-CHANGE-THIS-PRODUCTION-SECRET-2026",
)

# Shopier mağaza ürün linkleri & sunucu adresi
SHOPIER_PRODUCT_URL_1PC = os.environ.get(
    "LUMIDESK_SHOPIER_1PC_URL",
    "https://www.shopier.com/54304576",
)
SHOPIER_PRODUCT_URL_5PC = os.environ.get(
    "LUMIDESK_SHOPIER_5PC_URL",
    "https://www.shopier.com/54304646",
)
LICENSE_API_URL = os.environ.get("LUMIDESK_LICENSE_API_URL", "")
SUPPORT_URL = os.environ.get("LUMIDESK_SUPPORT_URL", "mailto:destek@lumidesk.app?subject=LumiDesk%20Lisans%20Yard%C4%B1m")

# Tek sabit müşteri lisans kodu (müşteriye .txt içinde gönderilen anahtar)
FIXED_MASTER_KEYS: dict[str, tuple[str, int]] = {
    "LUMI-PRO26-WINT5-9482K": ("5pc", 5),
}

# Fiyat etiketleri
PRICE_1PC_TRY = "₺149"
PRICE_5PC_TRY = "₺249"
PRICE_1PC_USD = "$6"
PRICE_5PC_USD = "$10"

_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


@dataclass
class LicenseResult:
    valid: bool
    plan: str = ""          # "1pc" veya "5pc"
    max_devices: int = 1
    message: str = ""
    mode: str = "offline"   # "online" veya "offline"


def get_machine_id() -> str:
    """Bilgisayar için anonimleştirilmiş, kararlı donanım parmak izi üretir."""
    raw = f"{platform.node()}|{platform.machine()}|{uuid.getnode()}|{os.environ.get('COMPUTERNAME', '')}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24].upper()


def _sign_payload(plan_code: str, token_a: str, token_b: str, secret: str = DEFAULT_SIGNING_SECRET) -> str:
    payload = f"LUMI|{plan_code}|{token_a}|{token_b}".encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
    chars = [_ALPHABET[b % len(_ALPHABET)] for b in digest[:5]]
    return "".join(chars)


def generate_license_key(plan: str = "1pc", secret: str = DEFAULT_SIGNING_SECRET) -> str:
    """
    Kriptografik olarak imzalanmış LumiDesk lisans anahtarı üretir.
    Biçim: LUMIDESK-P1XXX-XXXXX-SIGXX  (P1 = 1 PC, P5 = 5 PC)
    """
    plan_code = "P5" if plan.lower() in ("5pc", "five", "5") else "P1"
    rand_tail = "".join(secrets.choice(_ALPHABET) for _ in range(3))
    block1 = f"{plan_code}{rand_tail}"
    block2 = "".join(secrets.choice(_ALPHABET) for _ in range(5))
    sig = _sign_payload(plan_code, block1, block2, secret=secret)
    return f"LUMI-{block1}-{block2}-{sig}"


def normalize_key(key: str) -> str:
    return key.strip().upper().replace(" ", "")


def verify_key_offline(key: str, secret: str = DEFAULT_SIGNING_SECRET) -> LicenseResult:
    """Sabit müşteri anahtarını veya HMAC imzalı anahtarı anında doğrular."""
    clean = normalize_key(key)
    if clean in FIXED_MASTER_KEYS:
        plan, max_dev = FIXED_MASTER_KEYS[clean]
        return LicenseResult(True, plan=plan, max_devices=max_dev, message="ok", mode="offline")

    parts = clean.split("-")
    if len(parts) != 4 or parts[0] != "LUMI":
        return LicenseResult(False, message="invalid_format")
    block1, block2, sig = parts[1], parts[2], parts[3]
    if len(block1) != 5 or len(block2) != 5 or len(sig) != 5:
        return LicenseResult(False, message="invalid_format")

    plan_code = block1[:2]
    if plan_code not in ("P1", "P5"):
        return LicenseResult(False, message="invalid_key")

    expected = _sign_payload(plan_code, block1, block2, secret=secret)
    if not hmac.compare_digest(sig, expected):
        return LicenseResult(False, message="invalid_key")

    plan = "5pc" if plan_code == "P5" else "1pc"
    max_dev = 5 if plan == "5pc" else 1
    return LicenseResult(True, plan=plan, max_devices=max_dev, message="ok", mode="offline")


def activate_license_key(key: str, api_url: str = LICENSE_API_URL) -> LicenseResult:
    """
    Önce lisans sunucusuna (varsa) bağlanıp cihaz limiti (1 PC / 5 PC) kontrolüyle etkinleştirir.
    Sunucuya ulaşılamazsa kriptografik çevrimdışı doğrulamaya düşer.
    """
    clean = normalize_key(key)
    offline_check = verify_key_offline(clean)
    if not offline_check.valid:
        return offline_check

    # Çevrimiçi sunucu tanımlıysa etkinleştirme isteği dene
    if api_url:
        endpoint = f"{api_url.rstrip('/')}/api/activate"
        body = json.dumps({"license_key": clean, "machine_id": get_machine_id()}).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "LumiDesk/2.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("valid"):
                    return LicenseResult(
                        valid=True,
                        plan=data.get("plan", offline_check.plan),
                        max_devices=int(data.get("max_devices", offline_check.max_devices)),
                        message="ok",
                        mode="online",
                    )
                return LicenseResult(
                    valid=False,
                    message=data.get("error", "invalid_key"),
                    mode="online",
                )
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode("utf-8"))
                return LicenseResult(
                    valid=False,
                    message=err_data.get("error", "device_limit"),
                    mode="online",
                )
            except Exception:
                pass
        except Exception:
            # Sunucu çevrimdışıysa yerel HMAC doğrulaması geçerli sayılır
            pass

    return offline_check
