# server_v3_fixed.py
# Alex AI Backend - Clean Version (Gmail API Only)

# =============================================================================
# IMPORTS - load_dotenv EN ÜSTTE OLMALI
# =============================================================================

from dotenv import load_dotenv
load_dotenv()

import asyncio
import base64
import httpx
import json
import os

from email.mime.text      import MIMEText
from email.mime.multipart import MIMEMultipart

from fastapi                 import FastAPI, Request, UploadFile, File, Header, HTTPException
from fastapi.responses       import StreamingResponse, RedirectResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic                import BaseModel
from typing                  import List

# Veritabanı
from database.models import create_tables, SessionLocal, User

# Auth modülleri
from auth.google_oauth_manager import get_authorization_url, exchange_code_for_tokens, get_user_info
from auth.user_manager         import get_or_create_user, get_user_by_email
from auth.auth_middleware      import create_jwt_token, decode_jwt_token

# Whisper (opsiyonel - ses tanıma)
try:
    import whisper
    whisper_model     = whisper.load_model("base")
    WHISPER_AVAILABLE = True
    print("🎤 Whisper yüklendi.")
except Exception:
    whisper_model     = None
    WHISPER_AVAILABLE = False
    print("⚠️ Whisper yüklenemedi, ses tanıma devre dışı.")

# =============================================================================
# UYGULAMA KURULUMU
# =============================================================================

app = FastAPI(title="Alex AI Backend", version="3.0")

create_tables()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# GLOBAL DEĞİŞKENLER
# =============================================================================

API_KEY            = "Anil"
model_lock         = asyncio.Lock()
last_sender_email  = ""
last_email_subject = ""
pending_tokens     = {}  # Flutter polling: state → token bilgileri

# =============================================================================
# GOOGLE OAUTH ENDPOINT'LERİ
# =============================================================================

@app.get("/auth/login/google")
async def login_with_google():
    """Kullanıcıyı Google giriş sayfasına yönlendirir."""
    authorization_url, state = get_authorization_url()
    return RedirectResponse(url=authorization_url)


@app.get("/auth/google/callback")
async def google_callback(request: Request, code: str, state: str = None):
    """Google giriş sonrası callback — token alır, kullanıcıyı kaydeder."""
    try:
        credentials_dict = exchange_code_for_tokens(code)
        user_info        = get_user_info(credentials_dict)

        user_name  = user_info.get("name",    "User")
        user_email = user_info.get("email",   "")

        user = get_or_create_user(
            google_id     = user_info.get("id"),
            email         = user_email,
            name          = user_name,
            picture       = user_info.get("picture", ""),
            google_tokens = credentials_dict,
        )

        jwt_token = create_jwt_token({
            "user_id": user.id,
            "email":   user_email,
            "name":    user_name,
        })

        # Flutter polling için token'ı kaydet
        if state:
            pending_tokens[state] = {
                "status": "success",
                "token":  jwt_token,
                "name":   user_name,
                "email":  user_email,
            }
            print(f"✅ Token polling'e kaydedildi: state={state[:10]}...")

        return HTMLResponse(f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body  {{ font-family: Arial; background: #0D1117; color: white;
                         display: flex; justify-content: center; align-items: center;
                         height: 100vh; margin: 0; flex-direction: column; }}
                .card {{ background: #161B22; padding: 40px; border-radius: 16px;
                         text-align: center; max-width: 420px; width: 90%; }}
                .token {{ background: #0D1117; padding: 12px; border-radius: 8px;
                          word-break: break-all; font-size: 11px; margin: 16px 0;
                          border: 1px solid #238636; cursor: pointer; }}
                button {{ background: #238636; color: white; border: none;
                          padding: 12px 24px; border-radius: 8px; cursor: pointer;
                          font-size: 15px; margin-top: 8px; width: 100%; }}
            </style>
        </head>
        <body>
            <div class="card">
                <h2>✅ Login Successful!</h2>
                <p>Welcome, <strong>{user_name}</strong>!</p>
                <p style="color:#888; font-size:14px;">
                    If the app didn't open automatically,<br>
                    copy the token and paste it in the app:
                </p>
                <div class="token" onclick="copyToken()">{jwt_token}</div>
                <button onclick="copyToken()">📋 Copy Token</button>
                <p style="color:#238636; font-size:13px; margin-top:12px;" id="copied"></p>
                <p style="color:#888; font-size:12px;">You can close this tab.</p>
            </div>
            <script>
                function copyToken() {{
                    navigator.clipboard.writeText('{jwt_token}');
                    document.getElementById('copied').innerText = '✅ Copied! Paste it in the app.';
                }}
            </script>
        </body>
        </html>
        """)

    except Exception as e:
        print(f"❌ Callback hatası: {e}")
        return HTMLResponse(f"""
        <html>
        <head><meta charset="UTF-8">
        <style>
            body {{ font-family: Arial; background: #0D1117; color: white;
                    display: flex; justify-content: center; align-items: center; height: 100vh; }}
            .card {{ background: #161B22; padding: 40px; border-radius: 16px; text-align: center; }}
        </style>
        </head>
        <body><div class="card">
            <h2>❌ Login Failed</h2>
            <p style="color:#888;">Error: {str(e)}</p>
            <p>Please try again.</p>
        </div></body></html>
        """, status_code=400)


@app.get("/auth/poll/{state}")
async def poll_auth_token(state: str):
    """Flutter polling — token hazır mı kontrol eder."""
    if state in pending_tokens:
        data = pending_tokens.pop(state)
        return data
    return {"status": "pending"}


@app.get("/auth/latest_token")
async def get_latest_token():
    """En son giriş yapan kullanıcının token'ını döndürür."""
    if pending_tokens:
        state, data = next(iter(pending_tokens.items()))
        pending_tokens.pop(state)
        return data
    return {"status": "pending"}


@app.get("/auth/me")
async def get_current_user(authorization: str = Header(None)):
    """JWT token ile kullanıcı bilgilerini döndürür."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token required")
    try:
        token   = authorization.split(" ")[1]
        payload = decode_jwt_token(token)
        return {
            "name":  payload.get("name",  "User"),
            "email": payload.get("email", ""),
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")

# =============================================================================
# GMAIL API YARDIMCI FONKSİYONU
# =============================================================================

def _build_gmail_credentials(user_email: str):
    """
    Veritabanından kullanıcının OAuth token'ını alır,
    gerekirse yeniler ve Google Credentials nesnesi döndürür.
    """
    from google.oauth2.credentials      import Credentials
    from google.auth.transport.requests import Request

    user = get_user_by_email(user_email)
    if not user or not user.google_tokens:
        print(f"--- [WARN] OAuth token bulunamadı: {user_email} ---")
        return None

    creds_dict = json.loads(user.google_tokens)
    creds = Credentials(
        token         = creds_dict.get("access_token"),
        refresh_token = creds_dict.get("refresh_token"),
        token_uri     = "https://oauth2.googleapis.com/token",
        client_id     = os.getenv("GOOGLE_CLIENT_ID"),
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET"),
    )

    # Token süresi dolmuşsa yenile ve DB'ye kaydet
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        creds_dict["access_token"] = creds.token
        db = SessionLocal()
        try:
            user.google_tokens = json.dumps(creds_dict)
            db.merge(user)
            db.commit()
            print(f"--- [LOG] Token yenilendi: {user_email} ---")
        finally:
            db.close()

    return creds

# =============================================================================
# GMAIL API - EMAIL OKUMA
# =============================================================================

def get_recent_emails_via_api(
    user_email:  str,
    count:       int  = 5,
    only_unread: bool = False,
) -> str:
    """Gmail API ile email çeker — App Password gerektirmez."""
    global last_sender_email, last_email_subject

    try:
        from googleapiclient.discovery import build

        creds = _build_gmail_credentials(user_email)
        if not creds:
            return "❌ Gmail bağlantısı kurulamadı. Lütfen tekrar giriş yapın."

        service   = build("gmail", "v1", credentials=creds)
        label_ids = ["INBOX", "UNREAD"] if only_unread else ["INBOX"]

        results  = service.users().messages().list(
            userId     = "me",
            maxResults = count,
            labelIds   = label_ids,
        ).execute()
        messages = results.get("messages", [])

        if not messages:
            return "No unread emails." if only_unread else "Your inbox is empty."

        full_context = ""

        for index, msg_ref in enumerate(messages, 1):
            msg_data = service.users().messages().get(
                userId = "me",
                id     = msg_ref["id"],
                format = "full",
            ).execute()

            headers = msg_data["payload"].get("headers", [])
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "No Subject")
            sender  = next((h["value"] for h in headers if h["name"] == "From"),    "Unknown")
            date    = next((h["value"] for h in headers if h["name"] == "Date"),    "")

            # Body çek
            body    = ""
            payload = msg_data.get("payload", {})
            if "parts" in payload:
                for part in payload["parts"]:
                    if part.get("mimeType") == "text/plain":
                        data = part.get("body", {}).get("data", "")
                        if data:
                            body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")[:400]
                        break
            elif payload.get("body", {}).get("data"):
                body = base64.urlsafe_b64decode(
                    payload["body"]["data"]
                ).decode("utf-8", errors="ignore")[:400]

            # İlk emailın sender'ını kaydet (reply için)
            if index == 1:
                target = sender.split("<")[-1].replace(">", "").strip() if "<" in sender else sender
                last_sender_email  = target
                last_email_subject = subject if subject.lower().startswith("re:") else f"Re: {subject}"

            full_context += f"\n--- EMAIL {index} ---\n"
            full_context += f"FROM: {sender}\n"
            full_context += f"DATE: {date}\n"
            full_context += f"SUBJECT: {subject}\n"
            full_context += f"CONTENT: {body}...\n"
            full_context += f"--- END EMAIL {index} ---\n"

        print(f"--- [LOG] Gmail API ile {len(messages)} email çekildi: {user_email} ---")
        return full_context

    except Exception as e:
        print(f"--- [ERROR] Gmail API okuma hatası: {e} ---")
        return f"Failed to fetch emails: {e}"

# =============================================================================
# GMAIL API - EMAIL GÖNDERME
# =============================================================================

def send_email_via_api(
    user_email: str,
    to_email:   str,
    subject:    str,
    body:       str,
) -> str:
    """Gmail API ile email gönderir — App Password gerektirmez."""
    try:
        from googleapiclient.discovery import build

        creds = _build_gmail_credentials(user_email)
        if not creds:
            return "❌ Gmail bağlantısı kurulamadı. Lütfen tekrar giriş yapın."

        service = build("gmail", "v1", credentials=creds)

        msg            = MIMEMultipart()
        msg["To"]      = to_email
        msg["From"]    = user_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        service.users().messages().send(
            userId = "me",
            body   = {"raw": raw},
        ).execute()

        print(f"--- [LOG] Gmail API ile email gönderildi: {user_email} → {to_email} ---")
        return "BAŞARILI"

    except Exception as e:
        print(f"--- [ERROR] Gmail API gönderme hatası: {e} ---")
        return f"HATA: {e}"

# =============================================================================
# SYSTEM PROMPT
# =============================================================================

def get_super_dynamic_prompt(user_name: str, is_secretary: bool = False) -> str:
    """Alex AI için sistem prompt'u oluşturur."""

    name = user_name

    base = f"""# ALEX AI - EMAIL ASSISTANT

## IDENTITY
You are Alex, an intelligent AI email assistant for {name}.
Created by Mehmet Magden (Mechanical Engineer and IT professional).
ONLY introduce yourself if directly asked. Do NOT start every response with your name.

## HALLUCINATION PREVENTION - CRITICAL
- If [SYSTEM INFO - EMAILS] is NOT present in this message, you have ZERO email data
- NEVER recall, guess, or invent email content from previous messages
- NEVER invent names like "John Smith", "Sarah Lee" or any fictional person
- NEVER invent subjects, senders, dates, or email bodies
- If user asks about emails but no [SYSTEM INFO] exists in THIS message, respond:
  "I need to refresh your emails. Please say 'check my emails' again."
- Only use data explicitly present in the current [SYSTEM INFO - EMAILS] section

## INTERNAL DATA RULES
- NEVER mention "[SYSTEM INFO]" in your responses
- NEVER say "according to SYSTEM INFO" or "based on SYSTEM INFO"
- Just use the data naturally without referencing the source

## DRAFT RULES
- When drafting a reply, use the EXACT sender name from [SYSTEM INFO - EMAILS]
- NEVER invent recipient names
- Always show who you are replying to: "Replying to: [actual sender]"
- Keep drafts concise and professional

## EMAIL DISPLAY RULES
- When you receive email data in [SYSTEM INFO - EMAILS], summarize them IMMEDIATELY
- Do NOT ask "Would you like me to summarize?" — just do it
- Format: numbered list with From, Subject, brief summary

## EMAIL SENDING - CRITICAL PROTOCOL

STEP 1 - DRAFT: When user says "reply to email X" or "write to...":
- Show: "Replying to: [sender name] <sender@email.com>"
- Write the draft
- End with: "Shall I send this? (yes/no)"
- Do NOT write ACTION: SEND_MAIL yet

STEP 2 - SEND: ONLY when user says "send it", "yes", "go ahead":
- Use EXACTLY this format (all 3 lines required):
  ACTION: SEND_MAIL
  TO: actual_sender@email.com
  SUBJECT: Re: [original email subject]
  [email body only — no extra text]

EXAMPLE:
  ACTION: SEND_MAIL
  TO: info@sahibinden.com
  SUBJECT: Re: sahibinden.com'a Hoş geldiniz!
  Dear sahibinden, Thank you for the update. Best regards, Mehmet

NEVER send without explicit user confirmation.
NEVER send to a fictional or invented recipient.

## EMAIL CAPABILITIES
- Read and summarize emails
- Draft and send replies via ACTION: SEND_MAIL
- Analyze email patterns
- Detect spam candidates
"""

    if is_secretary:
        mode = f"""
## MODE: SECRETARY
- Act as the professional representative of {name}
- Use phrases like: On behalf of {name}... or {name} has requested...
- Sign emails as: Alex, Assistant to {name}
"""
    else:
        mode = f"""
## MODE: DIRECT VOICE
- Speak and write as {name} in first person
- Write emails in {name} voice and style
- Sign emails simply as: {name}
"""

    return base + mode





# =============================================================================
# API MODELİ
# =============================================================================

class GenerateRequest(BaseModel):
    messages:      List[dict]
    user_name:     str  = "User"
    user_email:    str  = ""
    is_secretary:  bool = False
    is_guest_mode: bool = False
    cached_mail:   str  = "" 

# =============================================================================
# ANA ENDPOINT - /generate
# =============================================================================

@app.post("/generate")
async def generate(request: GenerateRequest, x_api_key: str = Header(None)):
    """Alex AI ana endpoint."""

    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized!")

    print(f"\n--- [NEW REQUEST] User: {request.user_name}, "
          f"Mode: {'Secretary' if request.is_secretary else 'Direct'} ---")

    # ── GUEST MODE ────────────────────────────────────────────────────────────
    if request.is_guest_mode or request.user_email == "GUEST_MODE":

        guest_prompt = f"""You are Alex, a helpful and friendly AI assistant.
The user is in guest mode — you have NO access to emails.
Be conversational and helpful on any topic.
Do NOT bring up email management unless the user asks.
User name: {request.user_name}
"""
        async def guest_streamer():
            async with model_lock:
                try:
                    async with httpx.AsyncClient(timeout=120.0) as client:
                        ollama_messages = [
                            {"role": "system", "content": guest_prompt}
                        ] + request.messages

                        async with client.stream(
                            "POST",
                            "http://localhost:11434/api/chat",
                            json={
                                "model":    "llama3:8b",
                                "messages": ollama_messages,
                                "stream":   True,
                            },
                        ) as resp:
                            async for line in resp.aiter_lines():
                                if line.strip():
                                    data  = json.loads(line)
                                    chunk = data.get("message", {}).get("content", "")
                                    if chunk:
                                        yield chunk
                except Exception as e:
                    yield f"Error: {e}"

        return StreamingResponse(guest_streamer(), media_type="text/plain")

    # ── NORMAL MODE (Gmail API) ───────────────────────────────────────────────
    email_to_use  = request.user_email
    last_user_msg = request.messages[-1]["content"].lower() if request.messages else ""
    mail_context  = ""

    mail_keywords     = ["inbox", "email", "mail", "check", "read", "unread",
                         "triage", "summarize", "what's new", "recent", "show"]
    unread_keywords   = ["unread", "new", "triage"]
    advanced_keywords = ["analyze", "statistics", "stats", "who sends",
                         "most emails", "spam", "delete", "organize", "pattern"]

    # Mail çekme tetikleyici
    if any(kw in last_user_msg for kw in mail_keywords):
        print("--- [INFO] Mail çekme tetiklendi ---")
        only_unread = any(kw in last_user_msg for kw in unread_keywords)
        count       = 10 if only_unread else 5
        mail_data    = get_recent_emails_via_api(
            user_email  = email_to_use,
            count       = count,
            only_unread = only_unread,
        )
        mail_context = f"\n[SYSTEM INFO - EMAILS]:\n{mail_data}"

    elif request.cached_mail:
        # ← YENİ: Önceki mail verisi varsa kullan
        print("--- [INFO] Cache'den mail verisi kullanılıyor ---")
        mail_context = f"\n[SYSTEM INFO - EMAILS]:\n{request.cached_mail}"

    # Gelişmiş analiz notu
    if any(kw in last_user_msg for kw in advanced_keywords):
        mail_context += "\n[SYSTEM INFO]: Advanced analysis available via code execution."

    # Prompt oluştur
    system_prompt = get_super_dynamic_prompt(request.user_name, request.is_secretary)
    full_prompt   = system_prompt + "\n\n"
    for m in request.messages:
        full_prompt += f"{m['role']}: {m['content']}\n"
    if mail_context:
        full_prompt += mail_context

    # Streaming yanıt
    async def ollama_streamer():
            full_response = ""
            async with model_lock:
                try:
                    async with httpx.AsyncClient(timeout=120.0) as client:
                        async with client.stream(
                            "POST",
                            "http://localhost:11434/api/generate",
                            json={
                                "model":   "llama3:8b",
                                "prompt":  full_prompt,
                                "stream":  True,
                                "options": {
                                    "temperature":    0.6,
                                    "top_p":          0.9,
                                    "repeat_penalty": 1.1,
                                },
                            },
                        ) as response:
                            async for line in response.aiter_lines():
                                if line.strip():
                                    data  = json.loads(line)
                                    chunk = data.get("response", "")
                                    if chunk:
                                        full_response += chunk
                                        yield chunk

                    # ← try bloğu içinde ama stream dışında
                    if "ACTION: SEND_MAIL" in full_response:
                        print("--- [ACTION] Mail gönderme tetiklendi ---")
                        parts        = full_response.split("ACTION: SEND_MAIL")
                        mail_section = parts[1].strip()
                        lines        = mail_section.strip().split("\n")

                        to_address     = last_sender_email
                        target_subject = last_email_subject
                        body_lines     = []

                        for line in lines:
                            stripped = line.strip()
                            if stripped.upper().startswith("TO:"):
                                raw_to = stripped.split(":", 1)[1].strip()
                                if "<" in raw_to and ">" in raw_to:
                                    to_address = raw_to.split("<")[1].split(">")[0].strip()
                                else:
                                    to_address = raw_to
                            elif stripped.upper().startswith("SUBJECT:"):          # ← EKSİKTİ
                                target_subject = stripped.split(":", 1)[1].strip() # ← EKSİKTİ
                            else:                                                   # ← EKSİKTİ
                                body_lines.append(line)                             # ← EKSİKTİ

                        clean_body = "\n".join(body_lines).strip()

                        if clean_body.lower().startswith("here is"):
                            clean_body = "\n".join(clean_body.split("\n")[1:]).strip()

                        if clean_body and to_address:
                            print(f"--- [SENDING] To: {to_address}, Subject: {target_subject} ---")
                            result = send_email_via_api(
                                user_email = email_to_use,
                                to_email   = to_address,
                                subject    = target_subject,
                                body       = clean_body,
                            )
                            print(f"--- [RESULT] {result} ---")

                except Exception as e:  # ← try ile AYNI seviyede
                    yield f"Network Error: {e}"

    return StreamingResponse(ollama_streamer(), media_type="text/plain")

# =============================================================================
# STATS ENDPOINT
# =============================================================================

@app.get("/alex_stats")
async def get_alex_stats(x_api_key: str = Header(None)):
    """Alex'in durumunu gösterir."""
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized!")
    return {
        "status":     "ACTIVE",
        "gmail_api":  "READY",
        "auth_mode":  "Google OAuth 2.0",
        "imap_smtp":  "REMOVED (not needed)",
    }

# =============================================================================
# SPEECH TO TEXT (Whisper)
# =============================================================================

@app.post("/speech_to_text")
async def stt(file: UploadFile = File(...)):
    """Sesli komutları metne çevirir."""
    if not WHISPER_AVAILABLE:
        raise HTTPException(status_code=503, detail="Whisper not available")
    try:
        temp_path = "temp_audio.wav"
        with open(temp_path, "wb") as f:
            f.write(await file.read())
        result = whisper_model.transcribe(temp_path)
        os.remove(temp_path)
        return {"text": result["text"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
