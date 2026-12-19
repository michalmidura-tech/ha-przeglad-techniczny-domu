"""Backend SMTP oraz pełne logowanie połączenia dla integracji Przegląd Techniczny Domu."""
from __future__ import annotations

from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
import logging
import re
import smtplib
import socket
import ssl
import time
from typing import Any

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SMTP_SEND_URL = "/api/przeglad_domu_pl/smtp_send"
SMTP_LOGS_URL = "/api/przeglad_domu_pl/smtp_logs"
MAX_STORED_LOGS = 30
SMTP_TIMEOUT = 15


def _ts() -> str:
    """Zwraca znacznik czasu z milisekundami."""
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def _mask_secret(text: str, password: str) -> str:
    """Maskuje hasło oraz zakodowane dane logowania Base64 w logach SMTP."""
    masked = text
    if password:
        masked = masked.replace(password, "***")
    # Maskuj tokeny Base64 wyłącznie w wysyłanych komendach AUTH (nie w liście metod 250-AUTH)
    if "250" not in masked:
        masked = re.sub(
            r"(AUTH\s+PLAIN\s+)([A-Za-z0-9+/=]{6,})",
            r"\1[UKRYTO_BASE64]",
            masked,
            flags=re.IGNORECASE,
        )
        masked = re.sub(
            r"(AUTH\s+LOGIN\s+)(?!PLAIN\b|CRAM-MD5\b)([A-Za-z0-9+/=]{4,})",
            r"\1[UKRYTO_BASE64]",
            masked,
            flags=re.IGNORECASE,
        )
    return masked


class _TranscriptCollector:
    """Zbiera pełny, bezpieczny log sesji SMTP krok po kroku."""

    def __init__(self, password: str) -> None:
        self._password = password
        self.lines: list[str] = []
        self._hide_next_send = False

    def log(self, level: str, message: str) -> None:
        safe = _mask_secret(str(message), self._password)
        self.lines.append(f"[{_ts()}] [{level}] {safe}")

    def log_raw(self, args: tuple[Any, ...]) -> None:
        joined = " ".join(str(a) for a in args).strip()
        if not joined:
            return
        # Po odpowiedzi serwera 334 (oczekiwanie na login/hasło Base64 w AUTH LOGIN) ukryj kolejny send
        if "reply:" in joined and "334 " in joined:
            self._hide_next_send = True
        elif self._hide_next_send and joined.startswith("send:"):
            self._hide_next_send = False
            self.lines.append(f"[{_ts()}] [SMTP] send: [UKRYTE_DANE_LOGOWANIA_BASE64]")
            return
        safe = _mask_secret(joined, self._password)
        self.lines.append(f"[{_ts()}] [SMTP] {safe}")

    def text(self) -> str:
        return "\n".join(self.lines)


class _VerboseSMTP(smtplib.SMTP):
    """Klient SMTP przechwytujący pełną komunikację z serwerem."""

    def __init__(self, collector: _TranscriptCollector, *args: Any, **kwargs: Any) -> None:
        self._collector = collector
        super().__init__(*args, **kwargs)
        self.set_debuglevel(1)

    def _print_debug(self, *args: Any) -> None:
        self._collector.log_raw(args)


class _VerboseSMTP_SSL(smtplib.SMTP_SSL):
    """Klient SMTP_SSL przechwytujący pełną komunikację z serwerem."""

    def __init__(self, collector: _TranscriptCollector, *args: Any, **kwargs: Any) -> None:
        self._collector = collector
        super().__init__(*args, **kwargs)
        self.set_debuglevel(1)

    def _print_debug(self, *args: Any) -> None:
        self._collector.log_raw(args)


def _describe_tls(sock: Any) -> str:
    """Zwraca informacje o wynegocjowanym szyfrowaniu TLS."""
    if not isinstance(sock, ssl.SSLSocket):
        return "Brak TLS (połączenie nieszyfrowane)"
    proto = sock.version() or "nieznany"
    cipher = sock.cipher()
    cipher_name = cipher[0] if cipher else "nieznany"
    cert = sock.getpeercert() or {}
    subject = ""
    for item in cert.get("subject", ()):
        for k, v in item:
            if k == "commonName":
                subject = v
    return f"{proto}, szyfr={cipher_name}" + (f", certCN={subject}" if subject else "")


def _build_email_message(
    sender_email: str,
    sender_name: str,
    recipient: str,
    subject: str,
    body_text: str,
    body_html: str | None = None,
) -> EmailMessage:
    """Buduje poprawną wiadomość MIME (UTF-8, Plain + HTML) zgodną z filtrami antyspamowymi."""
    msg = EmailMessage()
    msg["From"] = formataddr((sender_name or "Przegląd Techniczny Domu", sender_email))
    msg["To"] = recipient
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    domain_part = sender_email.split("@")[1] if "@" in sender_email else "homeassistant.local"
    msg["Message-ID"] = make_msgid(domain=domain_part)
    msg["X-Mailer"] = "Przeglad Techniczny Domu (Home Assistant)"

    msg.set_content(body_text, charset="utf-8")
    if body_html:
        msg.add_alternative(body_html, subtype="html", charset="utf-8")
    return msg


def send_smtp_sync(payload: dict[str, Any]) -> dict[str, Any]:
    """Wykonuje prawdziwe połączenie SMTP, logowanie oraz wysyłkę i zwraca pełny raport."""
    t0 = time.monotonic()
    host = str(payload.get("host", "")).strip()
    port = int(payload.get("port") or 465)
    encryption = str(payload.get("encryption", "ssl")).strip().lower()
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    sender_name = str(payload.get("senderName", "Przegląd Techniczny Domu")).strip() or "Przegląd Techniczny Domu"
    sender_email = str(payload.get("senderEmail") or username).strip()
    recipient = str(payload.get("recipient", "")).strip()
    subject = str(payload.get("subject", "Test SMTP – Przegląd Techniczny Domu")).strip()
    body_text = str(payload.get("bodyText", "")).strip()
    body_html = payload.get("bodyHtml")
    verify_only = bool(payload.get("verifyOnly", False))
    allow_insecure_tls = bool(payload.get("allowInsecureTls", False))

    collector = _TranscriptCollector(password)
    collector.log("INFO", f"Start diagnostyki SMTP (tryb={'TYLKO LOGOWANIE' if verify_only else 'LOGOWANIE + WYSYŁKA'})")
    collector.log("INFO", f"Parametry: host={host}, port={port}, szyfrowanie={encryption.upper()}, login={username or '(brak)'}, odbiorca={recipient or '(brak)'}")

    # Walidacja wstępna
    if not host:
        collector.log("ERROR", "Brak adresu serwera SMTP.")
        return _result(False, "Brak adresu serwera SMTP", "Wpisz adres serwera SMTP (np. host432051.hostido.net.pl).", collector, t0)
    if not verify_only and not recipient:
        collector.log("ERROR", "Brak adresu e-mail odbiorcy.")
        return _result(False, "Brak adresu odbiorcy", "Wpisz adres e-mail odbiorcy powiadomień.", collector, t0)
    if not verify_only and not sender_email:
        collector.log("ERROR", "Brak adresu e-mail nadawcy / loginu SMTP.")
        return _result(False, "Brak adresu nadawcy", "Wpisz login / e-mail nadawcy (np. biuro@twojadomena.pl).", collector, t0)

    # Ostrzeżenie o typowej pomyłce port vs szyfrowanie
    if port == 465 and encryption == "starttls":
        collector.log("WARN", "UWAGA: Port 465 standardowo wymaga szyfrowania SSL/TLS, a wybrano STARTTLS! Połączenie prawdopodobnie zawiesi się lub zostanie odrzucone.")
    elif port == 587 and encryption == "ssl":
        collector.log("WARN", "UWAGA: Port 587 standardowo wymaga szyfrowania STARTTLS, a wybrano bezpośrednie SSL/TLS!")

    # 1. Rozwiązywanie DNS
    server_ip = ""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        server_ip = infos[0][4][0] if infos else ""
        collector.log("OK", f"DNS rozwiązany: {host} -> {server_ip}:{port}")
    except socket.gaierror as err:
        collector.log("ERROR", f"Błąd DNS dla hosta {host}: {err}")
        return _result(
            False,
            f"Błąd DNS ({host})",
            "Nie można znaleźć serwera SMTP w sieci. Sprawdź literówkę w nazwie serwera lub dostęp Home Assistant do internetu.",
            collector,
            t0,
        )

    # 2. Kontekst TLS
    ssl_ctx = ssl.create_default_context()
    if allow_insecure_tls:
        collector.log("WARN", "Włączono pomijanie weryfikacji certyfikatu SSL (allowInsecureTls=true).")
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE

    server: smtplib.SMTP | None = None
    tls_info = "Brak TLS"
    try:
        # 3. Połączenie TCP / TLS
        if encryption == "ssl":
            collector.log("INFO", f"Łączenie przez SMTP_SSL z {host}:{port} (timeout={SMTP_TIMEOUT}s)...")
            server = _VerboseSMTP_SSL(collector, host=host, port=port, timeout=SMTP_TIMEOUT, context=ssl_ctx)
            tls_info = _describe_tls(server.sock)
            collector.log("OK", f"Połączono SSL/TLS: {tls_info}")
            server.ehlo()
        else:
            collector.log("INFO", f"Łączenie TCP z {host}:{port} (timeout={SMTP_TIMEOUT}s)...")
            server = _VerboseSMTP(collector, host=host, port=port, timeout=SMTP_TIMEOUT)
            code, banner = server.ehlo()
            collector.log("OK", f"EHLO zakończone kodem {code}")
            if encryption == "starttls":
                collector.log("INFO", "Inicjowanie STARTTLS...")
                server.starttls(context=ssl_ctx)
                tls_info = _describe_tls(server.sock)
                collector.log("OK", f"STARTTLS aktywne: {tls_info}")
                server.ehlo()

        # Sprawdź dostępne metody AUTH
        esmtp_auth = server.esmtp_features.get("auth", "")
        collector.log("INFO", f"Metody uwierzytelniania serwera (AUTH): {esmtp_auth or 'nie zgłoszono'}")

        # 4. Pełne logowanie na skrzynkę SMTP
        if username:
            if not password:
                collector.log("WARN", "Podano login SMTP, ale pole hasła jest puste — próba logowania bez hasła prawdopodobnie nie powiedzie się.")
            collector.log("INFO", f"Logowanie użytkownika '{username}'...")
            auth_code, auth_msg = server.login(username, password)
            auth_decoded = auth_msg.decode("utf-8", errors="replace") if isinstance(auth_msg, bytes) else str(auth_msg)
            collector.log("OK", f"Logowanie udane: {auth_code} {auth_decoded}")
        else:
            collector.log("WARN", "Pominięto krok AUTH (brak loginu SMTP).")

        if verify_only:
            collector.log("OK", "Tryb weryfikacji zakończony pomyślnie — serwer przyjął połączenie i dane logowania.")
            server.quit()
            return _result(
                True,
                f"Zalogowano poprawnie ({host}:{port}, {encryption.upper()})",
                "Połączenie i uwierzytelnianie SMTP działają poprawnie.",
                collector,
                t0,
                tls_info=tls_info,
                server_ip=server_ip,
            )

        # 5. Budowanie i wysłanie wiadomości
        if not body_text:
            body_text = (
                "To jest testowa wiadomość z integracji Przegląd Techniczny Domu (Home Assistant).\n\n"
                f"Serwer SMTP: {host}:{port} ({encryption.upper()})\n"
                f"Nadawca: {sender_email}\n"
                f"Data wysłania: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
            )
        if not body_html:
            body_html = f"""<!DOCTYPE html>
<html lang="pl"><body style="font-family:Arial,sans-serif;background:#f4f7fe;padding:24px;color:#0f172a;">
  <div style="max-width:560px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;">
    <div style="background:linear-gradient(135deg,#4f46e5,#7c3aed,#ec4899);color:#ffffff;padding:20px 24px;">
      <h2 style="margin:0;font-size:20px;">Przegląd Techniczny Domu</h2>
      <p style="margin:6px 0 0;opacity:0.9;font-size:13px;">Weryfikacja konfiguracji poczty SMTP w Home Assistant</p>
    </div>
    <div style="padding:22px 24px;font-size:14px;line-height:1.6;">
      <p style="margin-top:0;"><strong>Poczta działa poprawnie!</strong></p>
      <p>{body_text.replace(chr(10), '<br>')}</p>
      <hr style="border:none;border-top:1px solid #e2e8f0;margin:18px 0;">
      <p style="font-size:12px;color:#64748b;margin:0;">Wiadomość wygenerowana automatycznie przez integrację Home Assistant: Przegląd Techniczny Domu.</p>
    </div>
  </div>
</body></html>"""

        msg = _build_email_message(
            sender_email=sender_email,
            sender_name=sender_name,
            recipient=recipient,
            subject=subject,
            body_text=body_text,
            body_html=body_html,
        )
        collector.log("INFO", f"Wysyłanie wiadomości: From={sender_email} -> To={recipient}, Subject='{subject}'")
        refused = server.send_message(msg)
        if refused:
            collector.log("ERROR", f"Serwer odrzucił część odbiorców: {refused}")
            server.quit()
            return _result(
                False,
                "Odrzucono odbiorcę",
                f"Serwer odrzucił adres odbiorcy: {refused}",
                collector,
                t0,
                tls_info=tls_info,
                server_ip=server_ip,
            )

        collector.log("OK", "Wiadomość zaakceptowana przez serwer SMTP do doręczenia (250 OK)!")
        try:
            server.quit()
        except smtplib.SMTPException:
            pass

        return _result(
            True,
            f"250 OK – wysłano przez {host}:{port} ({encryption.upper()})",
            "Wiadomość została fizycznie przyjęta przez serwer SMTP. Jeśli nie widać jej w Odebranych (zwłaszcza na Hotmail/Outlook), sprawdź folder Spam/Wiadomości-śmieci oraz rekordy SPF/DKIM domeny nadawcy.",
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )

    except smtplib.SMTPAuthenticationError as err:
        detail = err.smtp_error.decode("utf-8", errors="replace") if isinstance(err.smtp_error, bytes) else str(err.smtp_error)
        collector.log("ERROR", f"SMTPAuthenticationError ({err.smtp_code}): {detail}")
        return _result(
            False,
            f"Błąd logowania SMTP ({err.smtp_code})",
            "Serwer odrzucił login lub hasło. Sprawdź poprawność hasła skrzynki (w Gmail/iCloud użyj Hasła aplikacji) oraz upewnij się, że konto ma włączony dostęp SMTP.",
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )
    except smtplib.SMTPSenderRefused as err:
        detail = err.smtp_error.decode("utf-8", errors="replace") if isinstance(err.smtp_error, bytes) else str(err.smtp_error)
        collector.log("ERROR", f"SMTPSenderRefused ({err.smtp_code}): {detail}")
        return _result(
            False,
            f"Odrzucony nadawca ({err.smtp_code})",
            "Adres nadawcy musi być dokładnie taki sam jak login konta SMTP (np. biuro@midura.com.pl).",
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )
    except smtplib.SMTPRecipientsRefused as err:
        collector.log("ERROR", f"SMTPRecipientsRefused: {err.recipients}")
        return _result(
            False,
            "Odrzucony adres odbiorcy",
            f"Serwer odrzucił adres odbiorcy ({recipient}). Sprawdź poprawność adresu e-mail.",
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )
    except ssl.SSLCertVerificationError as err:
        collector.log("ERROR", f"SSLCertVerificationError: {err}")
        return _result(
            False,
            "Błąd certyfikatu SSL",
            "Certyfikat SSL serwera nie pasuje do wpisanej nazwy hosta. Sprawdź dokładną nazwę serwera w panelu hostingu albo włącz opcję 'Ignoruj niezgodność certyfikatu SSL'.",
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )
    except ssl.SSLError as err:
        collector.log("ERROR", f"SSLError: {err}")
        return _result(
            False,
            "Błąd szyfrowania SSL/TLS",
            "Niezgodność portu i szyfrowania! Dla portu 465 wybierz 'SSL / TLS (465)', a dla portu 587 wybierz 'STARTTLS (587)'.",
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )
    except (TimeoutError, socket.timeout) as err:
        collector.log("ERROR", f"TimeoutError po {SMTP_TIMEOUT}s: {err}")
        hint = (
            "Wybrano port 465 i STARTTLS — zmień szyfrowanie na 'SSL / TLS (465)' (albo port na 587 dla STARTTLS)!"
            if port == 465 and encryption == "starttls"
            else "Serwer nie odpowiedział w ciągu 15 s. Sprawdź port (465 = SSL/TLS, 587 = STARTTLS) lub zaporę sieciową."
        )
        return _result(False, "Przekroczono czas połączenia (Timeout)", hint, collector, t0, server_ip=server_ip)
    except ConnectionRefusedError as err:
        collector.log("ERROR", f"ConnectionRefusedError: {err}")
        return _result(
            False,
            "Połączenie odrzucone (Connection Refused)",
            f"Serwer {host} odrzucił połączenie na porcie {port}. Spróbuj portu 465 (SSL/TLS) lub 587 (STARTTLS).",
            collector,
            t0,
            server_ip=server_ip,
        )
    except smtplib.SMTPException as err:
        collector.log("ERROR", f"SMTPException: {type(err).__name__}: {err}")
        return _result(
            False,
            f"Błąd SMTP ({type(err).__name__})",
            str(err),
            collector,
            t0,
            tls_info=tls_info,
            server_ip=server_ip,
        )
    except OSError as err:
        collector.log("ERROR", f"OSError: {type(err).__name__}: {err}")
        return _result(
            False,
            f"Błąd sieci ({type(err).__name__})",
            str(err),
            collector,
            t0,
            server_ip=server_ip,
        )
    finally:
        if server is not None:
            try:
                server.close()
            except Exception:
                pass


def _result(
    ok: bool,
    status: str,
    hint: str,
    collector: _TranscriptCollector,
    t0: float,
    tls_info: str = "",
    server_ip: str = "",
) -> dict[str, Any]:
    duration_ms = int((time.monotonic() - t0) * 1000)
    collector.log("INFO", f"Zakończono w {duration_ms} ms (wynik={'SUKCES' if ok else 'BŁĄD'})")
    return {
        "ok": ok,
        "status": status,
        "hint": hint,
        "duration_ms": duration_ms,
        "tls_info": tls_info,
        "server_ip": server_ip,
        "timestamp": datetime.now().strftime("%d.%m.%Y, %H:%M:%S"),
        "transcript": collector.text(),
    }


class PrzegladSmtpSendView(HomeAssistantView):
    """Punkt końcowy REST API wysyłający prawdziwy e-mail SMTP z Home Assistant."""

    url = SMTP_SEND_URL
    name = "api:przeglad_domu_pl:smtp_send"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        """Obsługa żądania testu logowania lub wysyłki wiadomości SMTP."""
        hass: HomeAssistant = request.app["hass"]
        try:
            payload = await request.json()
        except Exception:
            return self.json({"ok": False, "status": "Błędne żądanie JSON", "hint": "Nieprawidłowe dane wejściowe.", "transcript": ""}, status_code=400)

        result = await hass.async_add_executor_job(send_smtp_sync, payload)

        # Zapisz wynik w logach systemowych Home Assistant
        if result["ok"]:
            _LOGGER.info(
                "Przegląd Techniczny Domu SMTP OK: %s (odbiorca=%s, czas=%dms)",
                result["status"],
                payload.get("recipient", ""),
                result["duration_ms"],
            )
        else:
            _LOGGER.error(
                "Przegląd Techniczny Domu SMTP BŁĄD: %s | %s\n%s",
                result["status"],
                result["hint"],
                result["transcript"],
            )

        # Zachowaj ostatnie logi w pamięci HA
        domain_data = hass.data.setdefault(DOMAIN, {})
        logs: list[dict[str, Any]] = domain_data.setdefault("smtp_logs", [])
        logs.insert(
            0,
            {
                "timestamp": result["timestamp"],
                "to": payload.get("recipient", ""),
                "subject": payload.get("subject", ""),
                "ok": result["ok"],
                "status": result["status"],
                "hint": result["hint"],
                "duration_ms": result["duration_ms"],
                "transcript": result["transcript"],
            },
        )
        del logs[MAX_STORED_LOGS:]

        return self.json(result)


class PrzegladSmtpLogsView(HomeAssistantView):
    """Zwraca status backendu SMTP oraz ostatnie logi z serwera Home Assistant."""

    url = SMTP_LOGS_URL
    name = "api:przeglad_domu_pl:smtp_logs"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        domain_data = hass.data.setdefault(DOMAIN, {})
        logs = domain_data.get("smtp_logs", [])
        return self.json({"ok": True, "backend": True, "version": "1.2.0", "logs": logs})


def async_register_smtp_views(hass: HomeAssistant) -> None:
    """Rejestruje punkty końcowe HTTP dla wysyłki SMTP (jednorazowo)."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get("smtp_views_registered"):
        return
    hass.http.register_view(PrzegladSmtpSendView())
    hass.http.register_view(PrzegladSmtpLogsView())
    domain_data["smtp_views_registered"] = True
