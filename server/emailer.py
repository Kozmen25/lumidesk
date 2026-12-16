"""LumiDesk lisans anahtarını müşterinin e-posta adresine şık HTML şablonuyla gönderir."""

from __future__ import annotations

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def send_license_email(
    to_email: str,
    license_key: str,
    plan: str,
    buyer_name: str = "",
    order_id: str = "",
) -> tuple[bool, str]:
    """
    SMTP ayarları (.env) tanımlıysa müşteriye lisans anahtarını e-posta ile gönderir.
    SMTP ayarlı değilse test modunda (dry-run) konsola yazıp True döner.
    """
    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    from_email = os.environ.get("SMTP_FROM", smtp_user or "noreply@lumidesk.app").strip()
    from_name = os.environ.get("SMTP_FROM_NAME", "LumiDesk Lisans").strip()
    download_url = os.environ.get(
        "LUMIDESK_DOWNLOAD_URL",
        "https://lumidesk.app/download/LumiDesk.exe",
    ).strip()

    plan_label = "5 PC Paketi (Ömür Boyu)" if plan == "5pc" else "1 PC Paketi (Ömür Boyu)"
    greeting = f"Merhaba {buyer_name}," if buyer_name else "Merhaba,"

    subject = f"❄️ LumiDesk Lisans Anahtarın Hazır! ({license_key})"

    text_body = (
        f"{greeting}\n\n"
        f"LumiDesk satın alımın için teşekkür ederiz!\n"
        f"Paket: {plan_label}\n"
        f"Sipariş No: {order_id or '-'}\n\n"
        f"Lisans Anahtarın:\n{license_key}\n\n"
        f"Windows Uygulamasını İndir (LumiDesk.exe):\n{download_url}\n\n"
        f"Nasıl Etkinleştirilir?\n"
        f"1. Yukarıdaki bağlantıdan LumiDesk.exe dosyasını indirip çalıştır.\n"
        f"2. Lisans ekranındaki 'Zaten bir anahtarın var mı?' kutusuna yukarıdaki anahtarı yapıştır.\n"
        f"3. 'Kilidi aç' butonuna tıkla — hepsi bu kadar!\n\n"
        f"Keyifli kullanımlar dileriz,\nLumiDesk Ekibi"
    )

    html_body = f"""\
<!doctype html>
<html lang="tr">
<body style="margin:0;padding:24px;background:#0B132B;font-family:'Segoe UI',Arial,sans-serif;color:#ECF2FF;">
  <div style="max-width:560px;margin:0 auto;background:#141E38;border:1px solid #26365C;border-radius:16px;padding:28px;">
    <div style="text-align:center;margin-bottom:20px;">
      <div style="font-size:36px;">❄️</div>
      <h1 style="margin:8px 0 4px;font-size:22px;color:#FFFFFF;">LumiDesk'e Hoş Geldin!</h1>
      <p style="margin:0;color:#93A8D1;font-size:14px;">{plan_label}</p>
    </div>
    <p style="font-size:15px;line-height:1.6;color:#DDE7FA;">{greeting}<br/>
    Shopier üzerinden yaptığın ödeme onaylandı. LumiDesk'in tüm efektlerini ve el boyaması dinamik duvar kâğıtlarını sonsuza dek açacak lisans anahtarın aşağıda:</p>
    <div style="margin:22px 0;padding:18px;background:#0C1428;border:2px dashed #38BDF8;border-radius:12px;text-align:center;">
      <div style="font-size:12px;color:#7FA6D9;letter-spacing:1px;margin-bottom:6px;">LİSANS ANAHTARIN</div>
      <div style="font-size:22px;font-weight:800;letter-spacing:1.5px;color:#FFFFFF;font-family:Consolas,monospace;">{license_key}</div>
    </div>
    <div style="text-align:center;margin:18px 0 22px;">
      <a href="{download_url}" style="display:inline-block;background:#2563EB;color:#FFFFFF;text-decoration:none;font-weight:800;font-size:15px;padding:13px 26px;border-radius:24px;">⬇️ LumiDesk Windows (.exe) İndir</a>
    </div>
    <div style="background:#1A2747;border-radius:12px;padding:14px 18px;font-size:13px;line-height:1.7;color:#CFDDF8;">
      <strong>Etkinleştirme Adımları:</strong><br/>
      1. Yukarıdaki butondan <strong>LumiDesk.exe</strong> dosyasını indirip çift tıkla (ek kurulum gerektirmez).<br/>
      2. Ödeme ekranının altındaki <strong>"Zaten bir anahtarın var mı?"</strong> alanına bu anahtarı yapıştır.<br/>
      3. <strong>"Kilidi aç"</strong> butonuna bas ve masaüstünün tadını çıkar!
    </div>
    <p style="margin-top:20px;font-size:12px;color:#7C8FB5;text-align:center;">
      Sipariş No: {order_id or '-'} • Destek için bu e-postayı yanıtlayabilirsin.
    </p>
  </div>
</body>
</html>"""

    if not smtp_host or not smtp_user or not smtp_pass:
        print(f"[DRY-RUN EMAIL] To: {to_email} | Key: {license_key} | Plan: {plan} | Order: {order_id}")
        return True, "dry_run_logged"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = to_email
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as server:
                server.login(smtp_user, smtp_pass)
                server.sendmail(from_email, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(from_email, [to_email], msg.as_string())
        return True, "sent"
    except Exception as exc:
        return False, str(exc)
